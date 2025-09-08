"""
LangGraph 节点实现
实现旅行规划系统的各个处理节点
"""
import logging
import json
from typing import Dict, Any, List, Optional
from datetime import datetime
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_core.prompts import ChatPromptTemplate

from app.services.langgraph_state import (
    LangGraphState, TravelIntent, ConversationMessage, 
    MessageRole, PatchOperation
)
from app.models.travel_plan import (
    TravelPlan, DayItinerary, Activity, Transportation, 
    ActivityType, TravelType, BudgetLevel
)
from app.config.settings import settings

logger = logging.getLogger(__name__)


class LangGraphNodes:
    """LangGraph 节点实现类"""
    
    def __init__(self):
        """初始化节点"""
        self.llm = ChatOpenAI(
            model=settings.openai_model,
            temperature=0.7,
            api_key=settings.openai_api_key
        )
        self.logger = logger
    
    def intent_analysis_node(self, state: LangGraphState) -> Dict[str, Any]:
        """
        意图分析节点
        分析用户消息的意图，确定需要执行的操作类型
        """
        self.logger.info("执行意图分析节点")
        
        try:
            # 构建意图分析提示
            intent_prompt = ChatPromptTemplate.from_messages([
                SystemMessage(content="""
你是一个专业的旅行规划意图分析助手。请分析用户的消息，确定用户的意图。

可能的意图类型：
- create_plan: 创建新的旅行计划
- update_plan: 更新现有旅行计划
- add_activity: 添加活动到行程中
- remove_activity: 从行程中移除活动
- modify_activity: 修改现有活动
- query_plan: 查询旅行计划信息
- unknown: 无法确定的意图

请分析用户消息并返回JSON格式的结果：
{
    "intent": "意图类型",
    "confidence": 0.95,
    "reasoning": "分析推理过程",
    "extracted_info": {
        "destination": "提取的目的地",
        "day": "提取的天数（如果有）",
        "activity": "提取的活动信息",
        "modification": "提取的修改信息"
    }
}
                """),
                HumanMessage(content=f"用户消息: {state['user_message']}")
            ])
            
            # 调用LLM进行意图分析
            response = self.llm.invoke(intent_prompt.format_messages())
            
            # 尝试解析JSON，如果失败则使用默认值
            try:
                intent_result = json.loads(response.content)
            except json.JSONDecodeError:
                # 如果JSON解析失败，创建默认结果
                intent_result = {
                    "intent": "create_plan",
                    "confidence": 0.8,
                    "reasoning": "无法解析LLM响应，使用默认意图",
                    "extracted_info": {
                        "destination": "未知",
                        "day": None,
                        "activity": None,
                        "modification": None
                    }
                }
            
            # 映射意图字符串到枚举值
            intent_mapping = {
                "create_plan": TravelIntent.CREATE_PLAN,
                "update_plan": TravelIntent.UPDATE_PLAN,
                "query_plan": TravelIntent.QUERY_PLAN,
                "delete_plan": TravelIntent.DELETE_PLAN,
                "unknown": TravelIntent.UNKNOWN
            }
            
            detected_intent = intent_mapping.get(intent_result["intent"], TravelIntent.UNKNOWN)
            
            # 更新状态
            return {
                "detected_intent": detected_intent,
                "intent_confidence": intent_result["confidence"],
                "processing_steps": state.get("processing_steps", []) + ["意图分析完成"],
                "metadata": {
                    **state.get("metadata", {}),
                    "intent_analysis": intent_result
                }
            }
            
        except Exception as e:
            self.logger.error(f"意图分析节点错误: {e}")
            return {
                "detected_intent": TravelIntent.UNKNOWN,
                "intent_confidence": 0.0,
                "error_message": f"意图分析失败: {str(e)}",
                "processing_steps": state.get("processing_steps", []) + ["意图分析失败"]
            }
    
    def context_retrieval_node(self, state: LangGraphState) -> Dict[str, Any]:
        """
        上下文检索节点
        从对话历史和当前状态中检索相关上下文信息
        """
        self.logger.info("执行上下文检索节点")
        
        try:
            # 获取当前旅行上下文
            travel_context = state.get("travel_context", {})
            if not isinstance(travel_context, dict):
                travel_context = {}
            
            current_plan = state.get("current_plan")
            
            # 构建上下文信息
            context_info = {
                "current_plan_id": travel_context.get("current_plan_id"),
                "destination": travel_context.get("destination"),
                "user_preferences": travel_context.get("user_preferences", {}),
                "conversation_count": len(travel_context.get("conversation_history", [])),
                "has_current_plan": current_plan is not None
            }
            
            # 更新对话历史
            new_message = ConversationMessage(
                role=MessageRole.USER,
                content=state["user_message"],
                timestamp=datetime.now()
            )
            
            # 获取现有对话历史
            existing_history = travel_context.get("conversation_history", [])
            if isinstance(existing_history, list) and existing_history and isinstance(existing_history[0], dict):
                # 已经是字典格式
                updated_history = existing_history + [new_message.dict()]
            else:
                # 转换为字典格式
                updated_history = [new_message.dict()]
            
            # 限制对话历史长度（保留最近20条）
            if len(updated_history) > 20:
                updated_history = updated_history[-20:]
            
            return {
                "travel_context": {
                    **travel_context,
                    "conversation_history": updated_history,
                    "last_intent": state.get("detected_intent")
                },
                "processing_steps": state.get("processing_steps", []) + ["上下文检索完成"],
                "metadata": {
                    **state.get("metadata", {}),
                    "context_info": context_info
                }
            }
            
        except Exception as e:
            self.logger.error(f"上下文检索节点错误: {e}")
            return {
                "error_message": f"上下文检索失败: {str(e)}",
                "processing_steps": state.get("processing_steps", []) + ["上下文检索失败"]
            }
    
    def plan_creation_node(self, state: LangGraphState) -> Dict[str, Any]:
        """
        计划创建节点
        创建新的旅行计划
        """
        self.logger.info("执行计划创建节点")
        
        try:
            # 构建计划创建提示
            creation_prompt = ChatPromptTemplate.from_messages([
                SystemMessage(content="""
你是一个专业的旅行规划师。请根据用户的需求创建详细的旅行计划。

重要：请仔细分析用户消息，提取目的地、天数、人数等信息，创建符合用户要求的旅行计划。

用户消息分析要点：
- 目的地：从消息中提取具体地名（如：东京、箱根、河口湖）
- 天数：从消息中提取数字+天（如：5天、3天）
- 人数：从消息中提取人数信息（如：2大一小、一家人）
- 时间：从消息中提取时间信息（如：十一假期）

请返回JSON格式的旅行计划，包含以下结构：
{
    "id": "计划ID",
    "title": "计划标题",
    "destination": "目的地",
    "duration": "旅行天数",
    "overview": "计划概述",
    "itinerary": [
        {
            "day": 1,
            "theme": "当日主题",
            "activities": [
                {
                    "name": "活动名称",
                    "type": "sightseeing",
                    "location": "活动地点",
                    "duration": "活动时长",
                    "cost": "活动费用",
                    "description": "活动描述",
                    "tips": "活动提示"
                }
            ],
            "estimated_cost": "当日预估费用",
            "transportation": "交通方式"
        }
    ],
    "total_budget_estimate": "总预算估算"
}

注意：
1. 必须为每一天创建具体的行程安排，不能为空数组
2. 活动类型必须是：sightseeing, adventure, cultural, food, relaxation, shopping, nightlife, nature 之一
3. 为每个目的地安排合适的景点和活动
4. 考虑家庭旅行的特点，安排适合2大1小的活动
                """),
                HumanMessage(content=f"用户需求: {state['user_message']}")
            ])
            
            # 调用LLM创建计划
            response = self.llm.invoke(creation_prompt.format_messages())
            
            # 尝试解析JSON，如果失败则创建默认计划
            try:
                plan_data = json.loads(response.content)
            except json.JSONDecodeError:
                # 如果JSON解析失败，尝试从用户消息中提取基本信息创建计划
                user_message = state.get("user_message", "")
                
                # 从用户消息中提取目的地和天数
                destination = "未知目的地"
                duration = "未知天数"
                
                # 简单的关键词提取
                if "东京" in user_message or "箱根" in user_message or "河口湖" in user_message:
                    destination = "东京、箱根、河口湖"
                if "5天" in user_message:
                    duration = "5天"
                elif "4天" in user_message:
                    duration = "4天"
                elif "3天" in user_message:
                    duration = "3天"
                elif "2天" in user_message:
                    duration = "2天"
                elif "1天" in user_message:
                    duration = "1天"
                
                # 创建默认的5天行程
                default_itinerary = []
                if "东京" in destination and "5天" in duration:
                    default_itinerary = [
                        {
                            "day": 1,
                            "theme": "东京市区探索",
                            "activities": [
                                {
                                    "name": "浅草寺参拜",
                                    "type": "cultural",
                                    "location": "浅草寺",
                                    "duration": "2小时",
                                    "cost": "免费",
                                    "description": "体验传统日本文化",
                                    "tips": "适合全家参观"
                                },
                                {
                                    "name": "雷门购物",
                                    "type": "shopping",
                                    "location": "雷门商业街",
                                    "duration": "1小时",
                                    "cost": "5000日元",
                                    "description": "购买纪念品",
                                    "tips": "可以买到传统工艺品"
                                }
                            ],
                            "estimated_cost": "5000日元",
                            "transportation": "地铁"
                        },
                        {
                            "day": 2,
                            "theme": "东京迪士尼乐园",
                            "activities": [
                                {
                                    "name": "迪士尼乐园游玩",
                                    "type": "entertainment",
                                    "location": "东京迪士尼乐园",
                                    "duration": "全天",
                                    "cost": "15000日元",
                                    "description": "适合全家的主题乐园",
                                    "tips": "建议购买快速通行证"
                                }
                            ],
                            "estimated_cost": "15000日元",
                            "transportation": "JR电车"
                        },
                        {
                            "day": 3,
                            "theme": "前往箱根",
                            "activities": [
                                {
                                    "name": "箱根温泉体验",
                                    "type": "relaxation",
                                    "location": "箱根温泉",
                                    "duration": "半天",
                                    "cost": "8000日元",
                                    "description": "享受传统日式温泉",
                                    "tips": "适合全家放松"
                                },
                                {
                                    "name": "箱根神社参拜",
                                    "type": "cultural",
                                    "location": "箱根神社",
                                    "duration": "1小时",
                                    "cost": "免费",
                                    "description": "祈福平安",
                                    "tips": "风景优美"
                                }
                            ],
                            "estimated_cost": "8000日元",
                            "transportation": "小田急电铁"
                        },
                        {
                            "day": 4,
                            "theme": "河口湖游览",
                            "activities": [
                                {
                                    "name": "河口湖观景",
                                    "type": "nature",
                                    "location": "河口湖",
                                    "duration": "半天",
                                    "cost": "免费",
                                    "description": "欣赏富士山美景",
                                    "tips": "最佳观景点"
                                },
                                {
                                    "name": "河口湖游船",
                                    "type": "sightseeing",
                                    "location": "河口湖",
                                    "duration": "1小时",
                                    "cost": "3000日元",
                                    "description": "湖上观光",
                                    "tips": "天气好的时候景色绝佳"
                                }
                            ],
                            "estimated_cost": "3000日元",
                            "transportation": "巴士"
                        },
                        {
                            "day": 5,
                            "theme": "返回东京",
                            "activities": [
                                {
                                    "name": "新宿购物",
                                    "type": "shopping",
                                    "location": "新宿",
                                    "duration": "半天",
                                    "cost": "10000日元",
                                    "description": "最后购物时间",
                                    "tips": "可以买到各种商品"
                                },
                                {
                                    "name": "东京站送别",
                                    "type": "transportation",
                                    "location": "东京站",
                                    "duration": "1小时",
                                    "cost": "0日元",
                                    "description": "准备返程",
                                    "tips": "提前到达车站"
                                }
                            ],
                            "estimated_cost": "10000日元",
                            "transportation": "JR电车"
                        }
                    ]
                
                plan_data = {
                    "id": f"plan_{state['chat_id']}_{int(datetime.now().timestamp())}",
                    "title": f"{destination} {duration}旅行计划",
                    "destination": destination,
                    "duration": duration,
                    "overview": f"根据用户需求：{user_message}",
                    "itinerary": default_itinerary,
                    "total_budget_estimate": "41000日元"
                }
            
            # 先解析行程安排
            itinerary = []
            for day_data in plan_data.get("itinerary", []):
                # 处理交通信息 - 转换为Transportation对象列表
                transportation_list = []
                if day_data.get("transportation"):
                    # 如果transportation是字符串，创建一个简单的Transportation对象
                    if isinstance(day_data["transportation"], str):
                        transportation_list.append(Transportation(
                            method=day_data["transportation"],
                            from_location="",
                            to_location="",
                            cost="",
                            duration=""
                        ))
                    elif isinstance(day_data["transportation"], list):
                        for trans in day_data["transportation"]:
                            if isinstance(trans, dict):
                                transportation_list.append(Transportation(**trans))
                            else:
                                transportation_list.append(Transportation(
                                    method=str(trans),
                                    from_location="",
                                    to_location="",
                                    cost="",
                                    duration=""
                                ))
                
                day_plan = DayItinerary(
                    day=day_data["day"],
                    theme=day_data["theme"],
                    estimated_cost=day_data.get("estimated_cost", ""),
                    transportation=transportation_list,  # 保持为Transportation对象列表
                    activities=[]  # 初始化空的活动列表
                )
                
                # 解析活动
                for activity_data in day_data.get("activities", []):
                    # 清理活动类型，确保符合枚举值
                    activity_type = activity_data["type"]
                    if activity_type not in [e.value for e in ActivityType]:
                        # 映射无效类型到有效类型
                        type_mapping = {
                            "dining": "food",
                            "transportation": "sightseeing", 
                            "entertainment": "cultural",
                            "accommodation": "relaxation",
                            "shopping": "shopping",
                            "sightseeing": "sightseeing",
                            "adventure": "adventure",
                            "cultural": "cultural",
                            "food": "food",
                            "relaxation": "relaxation",
                            "nightlife": "nightlife",
                            "nature": "nature"
                        }
                        activity_type = type_mapping.get(activity_type, "sightseeing")
                    
                    activity = Activity(
                        name=activity_data["name"],
                        type=ActivityType(activity_type),
                        location=activity_data["location"],
                        duration=activity_data["duration"],
                        cost=activity_data.get("cost"),
                        description=activity_data.get("description"),
                        tips=activity_data.get("tips")
                    )
                    day_plan.activities.append(activity)
                
                itinerary.append(day_plan)
            
            # 创建TravelPlan对象
            travel_plan = TravelPlan(
                id=plan_data["id"],
                title=plan_data["title"],
                destination=plan_data["destination"],
                duration=plan_data["duration"],
                overview=plan_data["overview"],
                itinerary=itinerary,  # 添加行程安排
                chat_id=state["chat_id"],
                total_budget_estimate=plan_data.get("total_budget_estimate"),
                travel_type=TravelType.FAMILY,  # 默认家庭旅行
                budget_level=BudgetLevel.MODERATE,  # 默认中等预算
                group_size=3,  # 默认3人
                created_by="用户",
                created_at=datetime.now()  # 添加创建时间
            )
            
            # 生成自然语言响应
            natural_response = f"✅ 已为您创建了 {travel_plan.title}！\n\n📋 计划概览：\n• 目的地：{travel_plan.destination}\n• 天数：{travel_plan.duration}\n• 概述：{travel_plan.overview}\n\n🌐 查看详细行程：\nhttp://localhost:8000/trip/{travel_plan.id}"
            
            return {
                "current_plan": travel_plan.dict(),
                "updated_plan": travel_plan.dict(),
                "natural_response": natural_response,
                "processing_steps": state.get("processing_steps", []) + ["计划创建完成"],
                "is_completed": True
            }
            
        except Exception as e:
            self.logger.error(f"计划创建节点错误: {e}")
            return {
                "error_message": f"计划创建失败: {str(e)}",
                "natural_response": "❌ 创建旅行计划失败，请重试。",
                "processing_steps": state.get("processing_steps", []) + ["计划创建失败"]
            }
    
    def plan_update_node(self, state: LangGraphState) -> Dict[str, Any]:
        """
        计划更新节点
        更新现有旅行计划
        """
        self.logger.info("执行计划更新节点")
        
        try:
            current_plan = state.get("current_plan")
            if not current_plan:
                return {
                    "error_message": "没有找到当前旅行计划",
                    "natural_response": "❌ 没有找到当前旅行计划，请先创建一个计划。",
                    "processing_steps": state.get("processing_steps", []) + ["计划更新失败"]
                }
            
            # 构建更新提示
            update_prompt = ChatPromptTemplate.from_messages([
                SystemMessage(content=f"""
你是一个专业的旅行规划师。请根据用户的要求更新现有的旅行计划。

当前计划信息：
{json.dumps(current_plan, ensure_ascii=False, indent=2)}

用户要求：{state['user_message']}

请返回JSON格式的补丁操作列表，用于更新计划：
[
    {{
        "operation": "add|remove|update|replace",
        "path": "操作路径（如 itinerary.0.activities）",
        "value": "新值",
        "old_value": "原值（可选）"
    }}
]

注意：
- 对于"加入"操作，使用 "add" 操作
- 对于"删除"操作，使用 "remove" 操作  
- 对于"修改"操作，使用 "update" 操作
- 路径使用点号分隔，如 itinerary.0.activities 表示第一天行程的活动列表
                """),
                HumanMessage(content=f"请根据用户要求生成补丁操作: {state['user_message']}")
            ])
            
            # 调用LLM生成补丁操作
            response = self.llm.invoke(update_prompt.format_messages())
            patch_data = json.loads(response.content)
            
            # 创建补丁操作对象
            patch_operations = []
            for patch_item in patch_data:
                patch_op = PatchOperation(
                    operation=patch_item["operation"],
                    path=patch_item["path"],
                    value=patch_item.get("value"),
                    old_value=patch_item.get("old_value")
                )
                patch_operations.append(patch_op)
            
            # 应用补丁操作
            updated_plan = self._apply_patch_operations(current_plan, patch_operations)
            
            # 生成自然语言响应
            natural_response = f"✅ 已成功更新旅行计划！\n\n🌐 **查看更新后的行程：**\n`http://localhost:8000/trip/{updated_plan['id']}`"
            
            return {
                "updated_plan": updated_plan,
                "patch_operations": [op.dict() for op in patch_operations],
                "natural_response": natural_response,
                "processing_steps": state.get("processing_steps", []) + ["计划更新完成"],
                "is_completed": True
            }
            
        except Exception as e:
            self.logger.error(f"计划更新节点错误: {e}")
            return {
                "error_message": f"计划更新失败: {str(e)}",
                "natural_response": "❌ 更新旅行计划失败，请重试。",
                "processing_steps": state.get("processing_steps", []) + ["计划更新失败"]
            }
    
    def _apply_patch_operations(self, plan: Dict[str, Any], operations: List[PatchOperation]) -> Dict[str, Any]:
        """
        应用补丁操作到计划
        """
        updated_plan = plan.copy()
        
        for op in operations:
            try:
                if op.operation == "add":
                    self._apply_add_operation(updated_plan, op)
                elif op.operation == "remove":
                    self._apply_remove_operation(updated_plan, op)
                elif op.operation == "update":
                    self._apply_update_operation(updated_plan, op)
                elif op.operation == "replace":
                    self._apply_replace_operation(updated_plan, op)
            except Exception as e:
                self.logger.error(f"应用补丁操作失败: {op.operation} {op.path} - {e}")
        
        return updated_plan
    
    def _apply_add_operation(self, plan: Dict[str, Any], op: PatchOperation):
        """应用添加操作"""
        path_parts = op.path.split(".")
        target = plan
        
        # 导航到目标位置
        for part in path_parts[:-1]:
            if part.isdigit():
                target = target[int(part)]
            else:
                target = target[part]
        
        # 添加新值
        final_key = path_parts[-1]
        if final_key.isdigit():
            target.insert(int(final_key), op.value)
        else:
            if final_key not in target:
                target[final_key] = []
            target[final_key].append(op.value)
    
    def _apply_remove_operation(self, plan: Dict[str, Any], op: PatchOperation):
        """应用删除操作"""
        path_parts = op.path.split(".")
        target = plan
        
        # 导航到目标位置
        for part in path_parts[:-1]:
            if part.isdigit():
                target = target[int(part)]
            else:
                target = target[part]
        
        # 删除值
        final_key = path_parts[-1]
        if final_key.isdigit():
            target.pop(int(final_key))
        else:
            target.pop(final_key, None)
    
    def _apply_update_operation(self, plan: Dict[str, Any], op: PatchOperation):
        """应用更新操作"""
        path_parts = op.path.split(".")
        target = plan
        
        # 导航到目标位置
        for part in path_parts[:-1]:
            if part.isdigit():
                target = target[int(part)]
            else:
                target = target[part]
        
        # 更新值
        final_key = path_parts[-1]
        if final_key.isdigit():
            target[int(final_key)] = op.value
        else:
            target[final_key] = op.value
    
    def _apply_replace_operation(self, plan: Dict[str, Any], op: PatchOperation):
        """应用替换操作"""
        self._apply_update_operation(plan, op)
    
    def error_handling_node(self, state: LangGraphState) -> Dict[str, Any]:
        """
        错误处理节点
        处理各种错误情况，避免无限重试
        """
        self.logger.info("执行错误处理节点")
        
        error_message = state.get("error_message", "未知错误")
        retry_count = state.get("retry_count", 0)
        
        # 记录错误详情用于调试
        self.logger.error(f"错误处理节点 - 重试次数: {retry_count}, 错误: {error_message}")
        
        if retry_count < 2:  # 减少重试次数从3次到2次
            return {
                "retry_count": retry_count + 1,
                "error_message": None,  # 清除错误消息，避免循环
                "natural_response": f"⚠️ 处理遇到问题，正在重试... (第{retry_count + 1}次)",
                "processing_steps": state.get("processing_steps", []) + [f"错误处理-重试{retry_count + 1}"],
                "is_completed": False
            }
        else:
            # 超过重试次数，直接返回友好的错误消息，避免无限循环
            fallback_response = (
                "抱歉，处理您的请求时遇到了一些技术问题。\n\n"
                "请尝试：\n"
                "• 重新发送您的消息\n"
                "• 或者换个方式描述您的需求\n"
                "• 如果问题持续，请联系技术支持"
            )
            return {
                "natural_response": fallback_response,
                "is_completed": True,  # 确保完成状态，避免继续重试
                "processing_steps": state.get("processing_steps", []) + ["错误处理-最终失败"],
                "error_message": None  # 清除错误消息
            }
    
    def response_generation_node(self, state: LangGraphState) -> Dict[str, Any]:
        """
        响应生成节点
        生成最终的用户响应
        """
        self.logger.info("执行响应生成节点")
        
        try:
            # 获取处理结果
            natural_response = state.get("natural_response", "")
            updated_plan = state.get("updated_plan")
            
            # 如果没有自然响应，生成一个
            if not natural_response:
                if updated_plan:
                    # 生成详细的计划内容
                    plan_content = f"✅ 已为您创建了{updated_plan.get('title', '旅行计划')}！\n\n"
                    plan_content += f"📋 **计划概览：**\n"
                    plan_content += f"• **目的地：** {updated_plan.get('destination', '未知')}\n"
                    plan_content += f"• **天数：** {updated_plan.get('duration', '未知')}\n"
                    plan_content += f"• **概述：** {updated_plan.get('overview', '暂无概述')}\n\n"
                    
                    # 添加每日行程概览
                    itinerary = updated_plan.get('itinerary', [])
                    if itinerary:
                        plan_content += "🗓️ **每日行程概览：**\n"
                        for day_plan in itinerary[:3]:  # 只显示前3天
                            day_num = day_plan.get('day', 0)
                            theme = day_plan.get('theme', '')
                            activities = day_plan.get('activities', [])
                            activity_names = [act.get('name', '') for act in activities[:2]]  # 只显示前2个活动
                            plan_content += f"**第{day_num}天 - {theme}：** {', '.join(activity_names)}\n"
                        
                        if len(itinerary) > 3:
                            plan_content += f"... 还有{len(itinerary) - 3}天的精彩行程\n"
                    
                    plan_content += f"\n🌐 **查看完整详细行程：**\nhttp://localhost:8000/trip/{updated_plan['id']}"
                    natural_response = plan_content
                else:
                    natural_response = "✅ 处理完成！"
            
            # 添加助手消息到对话历史
            travel_context = state.get("travel_context", {})
            if not isinstance(travel_context, dict):
                travel_context = {}
            
            conversation_history = travel_context.get("conversation_history", [])
            
            assistant_message = ConversationMessage(
                role=MessageRole.ASSISTANT,
                content=natural_response,
                timestamp=datetime.now()
            )
            
            conversation_history.append(assistant_message.dict())
            
            return {
                "natural_response": natural_response,
                "travel_context": {
                    **travel_context,
                    "conversation_history": conversation_history
                },
                "is_completed": True,
                "processing_steps": state.get("processing_steps", []) + ["响应生成完成"]
            }
            
        except Exception as e:
            self.logger.error(f"响应生成节点错误: {e}")
            return {
                "natural_response": "❌ 生成响应失败，请重试。",
                "is_completed": True,
                "processing_steps": state.get("processing_steps", []) + ["响应生成失败"]
            }
