import logging
import json
from typing import Dict, List, Any, Optional, Tuple
from openai import AsyncOpenAI
from app.config.settings import settings
from app.models.travel_plan import TravelPlan
from app.services.diff_patch_service import diff_patch_service
from app.services.state_manager import state_manager
from app.services.context_manager import context_manager

logger = logging.getLogger(__name__)


class IncrementalEditService:
    """增量编辑服务 - 确保只修改用户指定的部分"""
    
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.tools = [
            {
                "type": "function",
                "function": {
                    "name": "generate_patch_operations",
                    "description": "生成修改旅行计划的补丁操作",
                    "parameters": diff_patch_service.operation_schema
                }
            }
        ]
    
    async def edit_plan_incrementally(
        self,
        user_request: str,
        chat_id: int,
        conversation_history: List[Dict[str, str]] = None
    ) -> Tuple[Optional[str], Optional[TravelPlan]]:
        """
        增量编辑计划 - 只修改用户指定的部分
        """
        logger.info(f"Incremental edit request: {user_request[:50]}...")
        
        try:
            # 获取当前活跃计划
            current_state = state_manager.get_chat_active_plan(chat_id)
            if not current_state:
                return "❌ 没有找到活跃的旅行计划，请先创建一个计划。", None
            
            # 添加对话消息到上下文管理器
            context_manager.add_conversation_message(chat_id, "user", user_request)
            
            # 生成补丁操作
            patch_operations = await self._generate_patch_operations(
                user_request, 
                current_state.plan_data, 
                conversation_history
            )
            
            if not patch_operations:
                return "❌ 无法理解您的修改请求，请重新描述。", None
            
            # 应用补丁操作
            updated_data = diff_patch_service.apply_patch(
                current_state.plan_data, 
                patch_operations
            )
            
            # 验证更新后的数据
            try:
                updated_plan = TravelPlan(**updated_data)
            except Exception as e:
                logger.error(f"Validation failed for updated plan: {e}")
                return "❌ 修改后的计划数据验证失败，请重试。", None
            
            # 更新状态管理器
            state_manager.update_plan_state(current_state.plan_id, updated_data)
            
            # 更新上下文管理器
            context_manager.update_travel_context(
                chat_id=chat_id,
                plan_id=updated_plan.id,
                plan_title=updated_plan.title,
                destination=updated_plan.destination,
                itinerary=updated_plan.model_dump()
            )
            context_manager.add_conversation_message(chat_id, "assistant", f"已更新旅行计划: {updated_plan.title}")
            
            # 生成自然语言回复
            natural_response = await self._generate_edit_response(
                user_request, 
                patch_operations, 
                updated_plan
            )
            
            return natural_response, updated_plan
            
        except Exception as e:
            logger.error(f"Error in incremental edit: {e}")
            return f"❌ 修改计划时出错: {str(e)}", None
    
    async def _generate_patch_operations(
        self,
        user_request: str,
        current_plan: Dict[str, Any],
        conversation_history: List[Dict[str, str]] = None
    ) -> Optional[List[Dict[str, Any]]]:
        """生成补丁操作"""
        
        # 构建消息列表
        # 确保 current_plan 中的 datetime 对象被序列化
        import json
        from datetime import datetime
        
        def json_serializer(obj):
            if isinstance(obj, datetime):
                return obj.isoformat()
            raise TypeError(f"Object of type {type(obj)} is not JSON serializable")
        
        # 序列化当前计划数据
        current_plan_serialized = json.loads(json.dumps(current_plan, default=json_serializer))
        
        messages = [
            {
                "role": "system",
                "content": diff_patch_service.get_patch_system_prompt(current_plan_serialized, user_request)
            }
        ]
        
        # 添加对话历史
        if conversation_history:
            for msg in conversation_history[-3:]:  # 只取最近3条
                messages.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })
        
        # 添加用户请求
        messages.append({
            "role": "user",
            "content": user_request
        })
        
        try:
            response = await self.client.chat.completions.create(
                model=settings.openai_model,
                messages=messages,
                tools=self.tools,
                tool_choice={"type": "function", "function": {"name": "generate_patch_operations"}},
                temperature=0.1,  # 低温度确保一致性
                max_tokens=2000
            )
            
            if response.choices and response.choices[0].message.tool_calls:
                tool_call = response.choices[0].message.tool_calls[0]
                if tool_call.function.name == "generate_patch_operations":
                    function_args = json.loads(tool_call.function.arguments)
                    operations = function_args.get("operations", [])
                    
                    logger.info(f"Generated {len(operations)} patch operations")
                    return operations
            
            return None
            
        except Exception as e:
            logger.error(f"Error generating patch operations: {e}")
            return None
    
    async def _generate_edit_response(
        self,
        user_request: str,
        patch_operations: List[Dict[str, Any]],
        updated_plan: TravelPlan
    ) -> str:
        """生成编辑响应"""
        
        # 分析操作类型
        operation_summary = []
        for op in patch_operations:
            op_type = op.get("operation", "unknown")
            target = op.get("target_path", "unknown")
            
            if op_type == "add":
                if "activities" in target:
                    day_num = target.split(".")[1] if "." in target else "1"
                    operation_summary.append(f"在第{day_num}天添加了新活动")
                else:
                    operation_summary.append(f"添加了{target}")
            elif op_type == "update":
                if "theme" in target:
                    day_num = target.split(".")[1] if "." in target else "1"
                    operation_summary.append(f"更新了第{day_num}天的主题")
                else:
                    operation_summary.append(f"更新了{target}")
            elif op_type == "remove":
                if "activities" in target:
                    day_num = target.split(".")[1] if "." in target else "1"
                    operation_summary.append(f"从第{day_num}天删除了活动")
                else:
                    operation_summary.append(f"删除了{target}")
        
        # 生成响应
        if operation_summary:
            response = f"✅ 已成功修改旅行计划！\n\n"
            response += f"修改内容：\n"
            for summary in operation_summary:
                response += f"• {summary}\n"
            response += f"\n计划标题：{updated_plan.title}\n"
            response += f"目的地：{updated_plan.destination}\n"
            response += f"天数：{updated_plan.duration}\n\n"
            response += f"你可以继续修改这个计划，或者查看详细行程！"
        else:
            response = f"✅ 旅行计划已更新！\n\n"
            response += f"计划标题：{updated_plan.title}\n"
            response += f"目的地：{updated_plan.destination}\n"
            response += f"天数：{updated_plan.duration}\n\n"
            response += f"你的计划已经按照要求进行了修改！"
        
        return response
    
    def get_plan_state_summary(self, chat_id: int) -> Dict[str, Any]:
        """获取计划状态摘要"""
        return state_manager.get_state_summary(chat_id)
    
    def create_new_plan_state(self, plan_data: Dict[str, Any], chat_id: int) -> str:
        """创建新的计划状态"""
        return state_manager.create_plan_state(plan_data, chat_id)
    
    def get_plan_history(self, chat_id: int) -> List[Dict[str, Any]]:
        """获取计划历史"""
        active_plan = state_manager.get_chat_active_plan(chat_id)
        if not active_plan:
            return []
        
        history = state_manager.get_plan_history(active_plan.plan_id)
        return [
            {
                "version": state.version,
                "last_modified": state.last_modified.isoformat(),
                "title": state.plan_data.get("title", "Unknown"),
                "is_active": state.is_active
            }
            for state in history
        ]


# 全局增量编辑服务实例
incremental_edit_service = IncrementalEditService()
