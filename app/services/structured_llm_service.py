import logging
import json
from typing import Optional, List, Dict, Any
from openai import AsyncOpenAI
from app.config.settings import settings
from app.models.travel_plan import TravelPlan
from app.services.conversation_memory import conversation_memory
from app.services.context_manager import context_manager

logger = logging.getLogger(__name__)


class StructuredLLMService:
    """使用 OpenAI Function Calling 的结构化 LLM 服务"""
    
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model
        
    def _get_travel_plan_schema(self) -> Dict[str, Any]:
        """获取 TravelPlan 的 JSON Schema"""
        return {
            "type": "function",
            "function": {
                "name": "create_travel_plan",
                "description": "创建一个详细的旅行计划",
                "parameters": TravelPlan.model_json_schema()
            }
        }
    
    def _clean_travel_plan_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """清理旅行计划数据，修复常见问题"""
        # 确保必需字段存在
        if 'total_budget_estimate' not in data:
            data['total_budget_estimate'] = "待定"
        if 'created_by' not in data:
            data['created_by'] = "user"
        if 'chat_id' not in data:
            data['chat_id'] = 1
        
        # 清理行程数据
        if 'itinerary' in data:
            for day in data['itinerary']:
                # 确保每天都有estimated_cost
                if 'estimated_cost' not in day:
                    day['estimated_cost'] = "待定"
                
                if 'activities' in day:
                    for activity in day['activities']:
                        if 'type' in activity:
                            # 修复活动类型
                            activity_type = activity['type'].lower()
                            if activity_type == 'transportation':
                                activity['type'] = 'relaxation'  # 将交通改为放松
                            elif activity_type not in ['sightseeing', 'adventure', 'cultural', 'food', 'relaxation', 'shopping', 'nightlife', 'nature']:
                                # 映射其他类型到有效类型
                                if '购物' in activity_type or 'shopping' in activity_type:
                                    activity['type'] = 'shopping'
                                elif '文化' in activity_type or 'cultural' in activity_type:
                                    activity['type'] = 'cultural'
                                elif '观光' in activity_type or 'sightseeing' in activity_type:
                                    activity['type'] = 'sightseeing'
                                elif '美食' in activity_type or 'food' in activity_type:
                                    activity['type'] = 'food'
                                elif '放松' in activity_type or 'relaxation' in activity_type:
                                    activity['type'] = 'relaxation'
                                else:
                                    activity['type'] = 'sightseeing'  # 默认为观光
        return data
    
    async def generate_travel_plan_with_response(
        self, 
        user_message: str, 
        conversation_history: List[Dict[str, str]] = None,
        chat_id: int = None
    ) -> tuple[Optional[str], Optional[TravelPlan]]:
        """
        使用 OpenAI Function Calling 生成结构化的旅行计划
        """
        logger.info(f"Generating structured travel plan with message: {user_message[:50]}...")
        
        try:
            # 添加对话消息到上下文管理器
            if chat_id:
                context_manager.add_conversation_message(chat_id, "user", user_message)
            
            # 使用增强的系统提示
            system_content = context_manager.get_enhanced_system_prompt(user_message, chat_id) if chat_id else """你是一个专业的旅行规划助手。请根据用户的需求，创建一个详细的旅行计划。

重要提示：
1. 活动类型必须使用以下英文枚举值之一：sightseeing, adventure, cultural, food, relaxation, shopping, nightlife, nature
   - 不要使用 transportation 作为活动类型，交通信息应该放在 transportation 字段中
2. 每个行程天必须包含estimated_cost字段
3. 使用提供的函数来生成结构化的旅行计划数据。
4. 根据用户消息的语言习惯生成相应语言的内容（如果用户用中文发消息，就用中文生成；如果用户用英文发消息，就用英文生成）
5. 仔细分析用户的请求，如果用户提到"这个方案"、"这个行程"、"这个计划"等，说明用户是在讨论现有的行程，请从对话历史中提取最近讨论的目的地信息来生成相应的行程计划"""
            
            # 构建消息列表
            messages = [
                {
                    "role": "system", 
                    "content": system_content
                }
            ]
            
            # 添加对话历史
            if conversation_history:
                for msg in conversation_history:
                    messages.append({
                        "role": msg["role"],
                        "content": msg["content"]
                    })
            
            # 添加用户消息
            messages.append({
                "role": "user",
                "content": user_message
            })
            
            # 调用 OpenAI API
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=[self._get_travel_plan_schema()],
                tool_choice={"type": "function", "function": {"name": "create_travel_plan"}},
                temperature=0.7,
                max_tokens=4000
            )
            
            # 解析响应
            message = response.choices[0].message
            
            if message.tool_calls and len(message.tool_calls) > 0:
                tool_call = message.tool_calls[0]
                if tool_call.function.name == "create_travel_plan":
                    # 解析函数调用参数
                    function_args = json.loads(tool_call.function.arguments)
                    logger.info(f"Successfully generated structured plan: {function_args.get('title', 'Unknown')}")
                    
                    # 清理数据：修复活动类型
                    function_args = self._clean_travel_plan_data(function_args)
                    
                    # 创建 TravelPlan 对象
                    travel_plan = TravelPlan(**function_args)
                    
                    # 更新上下文管理器
                    if chat_id:
                        context_manager.update_travel_context(
                            chat_id=chat_id,
                            plan_id=travel_plan.id,
                            plan_title=travel_plan.title,
                            destination=travel_plan.destination,
                            itinerary=travel_plan.model_dump()
                        )
                        context_manager.add_conversation_message(chat_id, "assistant", f"已创建旅行计划: {travel_plan.title}")
                    
                    # 生成自然语言回复
                    natural_response = await self._generate_natural_response(travel_plan, user_message)
                    
                    return natural_response, travel_plan
                else:
                    logger.error(f"Unexpected tool call: {tool_call.function.name}")
                    return None, None
            else:
                logger.error("No tool calls found in response")
                return None, None
                
        except Exception as e:
            logger.error(f"生成旅行计划时出错: {e}")
            return None, None
    
    async def _generate_natural_response(self, travel_plan: TravelPlan, user_message: str) -> str:
        """生成自然语言回复"""
        try:
            prompt = f"""基于以下旅行计划，为用户生成一个友好、详细的自然语言回复：

旅行计划：
- 标题：{travel_plan.title}
- 目的地：{travel_plan.destination}
- 天数：{travel_plan.duration}
- 类型：{travel_plan.travel_type}
- 预算：{travel_plan.budget_level}
- 概述：{travel_plan.overview}

用户原始请求：{user_message}

请生成一个温暖、专业的回复，介绍这个旅行计划的亮点，并询问用户是否满意这个安排。"""
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "你是一个友好的旅行规划助手。"},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=500,
                temperature=0.7
            )
            
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"生成自然语言回复时出错: {e}")
            return f"我已经为你制定了一个精彩的{travel_plan.destination}旅行计划！这个{travel_plan.duration}的行程包含了丰富的景点和活动，非常适合{travel_plan.travel_type}旅行。你觉得这个安排怎么样？"
    
    async def generate_travel_plan(
        self, 
        user_message: str, 
        conversation_history: List[Dict[str, str]] = None
    ) -> Optional[TravelPlan]:
        """保持向后兼容的方法"""
        _, travel_plan = await self.generate_travel_plan_with_response(user_message, conversation_history)
        return travel_plan
    
    async def update_travel_plan(
        self,
        existing_plan: TravelPlan,
        update_request: str,
        conversation_history: List[Dict[str, str]] = None,
        chat_id: int = None
    ) -> Optional[TravelPlan]:
        """
        更新现有的旅行计划
        """
        logger.info(f"Updating travel plan: {existing_plan.title}")
        
        try:
            # 添加对话消息到上下文管理器
            if chat_id:
                context_manager.add_conversation_message(chat_id, "user", update_request)
            
            # 使用增强的系统提示
            system_content = f"""你是一个专业的旅行规划助手。用户想要更新现有的旅行计划。

现有计划信息：
标题：{existing_plan.title}
目的地：{existing_plan.destination}
天数：{existing_plan.duration}
计划ID：{existing_plan.id}

请根据用户的更新请求，生成一个更新后的完整旅行计划。注意：
- 必须使用完全相同的计划ID：{existing_plan.id}（不要生成新的ID）
- 必须保持相同的创建时间和创建者信息
- 只更新用户要求修改的部分，其他部分保持不变
- 在生成的JSON中，id字段必须是：{existing_plan.id}
- 根据用户消息的语言习惯生成相应语言的内容
- 必须基于现有计划的目的地（{existing_plan.destination}）来生成行程内容，不要改变目的地

重要提示：
1. 活动类型必须使用以下英文枚举值之一：sightseeing, adventure, cultural, food, relaxation, shopping, nightlife, nature
2. 每个行程天必须包含estimated_cost字段
3. 使用提供的函数来生成结构化的旅行计划数据
4. 文本内容应该与用户消息的语言保持一致

更新请求特殊指导：
- 如果用户要求"加入"或"添加"某个活动到某一天，请保持该天的其他活动不变，只添加新活动
- 不要删除现有的活动，只是在现有基础上增加
- 保持原有的行程结构和时间安排
- 确保新添加的活动与当天主题相符"""

            # 构建消息列表
            messages = [
                {
                    "role": "system", 
                    "content": system_content
                }
            ]
            
            # 添加对话历史
            if conversation_history:
                for msg in conversation_history:
                    messages.append({
                        "role": msg["role"],
                        "content": msg["content"]
                    })
            
            # 添加用户更新请求
            messages.append({
                "role": "user",
                "content": f"请更新我的旅行计划：{update_request}"
            })
            
            # 调用 OpenAI API
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=[self._get_travel_plan_schema()],
                tool_choice={"type": "function", "function": {"name": "create_travel_plan"}},
                temperature=0.7,
                max_tokens=4000
            )
            
            # 解析响应
            message = response.choices[0].message
            
            if message.tool_calls and len(message.tool_calls) > 0:
                tool_call = message.tool_calls[0]
                if tool_call.function.name == "create_travel_plan":
                    # 解析函数调用参数
                    function_args = json.loads(tool_call.function.arguments)
                    logger.info(f"Successfully updated structured plan: {function_args.get('title', 'Unknown')}")
                    
                    # 强制保持原有的ID和其他关键字段（在清理之前设置）
                    original_id = existing_plan.id
                    original_created_at = existing_plan.created_at
                    original_created_by = existing_plan.created_by
                    original_chat_id = existing_plan.chat_id
                    
                    # 清理数据：修复活动类型
                    function_args = self._clean_travel_plan_data(function_args)
                    
                    # 确保保持原有的ID和其他关键字段
                    function_args["id"] = original_id
                    function_args["created_at"] = original_created_at
                    function_args["created_by"] = original_created_by
                    function_args["chat_id"] = original_chat_id
                    
                    # 创建更新后的 TravelPlan 对象
                    updated_plan = TravelPlan(**function_args)
                    
                    # 更新上下文管理器
                    if chat_id:
                        context_manager.update_travel_context(
                            chat_id=chat_id,
                            plan_id=updated_plan.id,
                            plan_title=updated_plan.title,
                            destination=updated_plan.destination,
                            itinerary=updated_plan.model_dump()
                        )
                        context_manager.add_conversation_message(chat_id, "assistant", f"已更新旅行计划: {updated_plan.title}")
                    
                    return updated_plan
                else:
                    logger.error(f"Unexpected tool call: {tool_call.function.name}")
                    return None
            else:
                logger.error("No tool calls found in update response")
                return None
                
        except Exception as e:
            logger.error(f"更新旅行计划时出错: {e}")
            return None


# 创建全局实例
structured_llm_service = StructuredLLMService()