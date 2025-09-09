import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
import json
import re

logger = logging.getLogger(__name__)


@dataclass
class TravelContext:
    """旅行上下文信息"""
    current_destination: Optional[str] = None
    current_plan_id: Optional[str] = None
    current_plan_title: Optional[str] = None
    current_itinerary: Optional[Dict[str, Any]] = None
    last_mentioned_day: Optional[int] = None
    last_mentioned_activities: List[str] = None
    user_preferences: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.last_mentioned_activities is None:
            self.last_mentioned_activities = []
        if self.user_preferences is None:
            self.user_preferences = {}


class ContextManager:
    """基于成熟框架的对话上下文管理器"""
    
    def __init__(self):
        self.travel_contexts: Dict[int, TravelContext] = {}
        self.conversation_histories: Dict[int, List[Dict[str, str]]] = {}
        
    def get_travel_context(self, chat_id: int) -> TravelContext:
        """获取或创建旅行上下文"""
        if chat_id not in self.travel_contexts:
            self.travel_contexts[chat_id] = TravelContext()
        return self.travel_contexts[chat_id]
    
    def update_travel_context(
        self, 
        chat_id: int, 
        plan_id: str = None,
        plan_title: str = None,
        destination: str = None,
        itinerary: Dict[str, Any] = None
    ):
        """更新旅行上下文"""
        context = self.get_travel_context(chat_id)
        
        if plan_id:
            context.current_plan_id = plan_id
        if plan_title:
            context.current_plan_title = plan_title
        if destination:
            context.current_destination = destination
        if itinerary:
            context.current_itinerary = itinerary
            
        logger.info(f"Updated travel context for chat {chat_id}: plan_id={plan_id}, destination={destination}")
    
    def add_conversation_message(
        self, 
        chat_id: int, 
        role: str, 
        content: str, 
        metadata: Dict[str, Any] = None
    ):
        """添加对话消息到历史"""
        if chat_id not in self.conversation_histories:
            self.conversation_histories[chat_id] = []
        
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        }
        
        self.conversation_histories[chat_id].append(message)
        
        # 保持最近20条消息
        if len(self.conversation_histories[chat_id]) > 20:
            self.conversation_histories[chat_id] = self.conversation_histories[chat_id][-20:]
    
    def get_conversation_history(self, chat_id: int, max_messages: int = 10) -> List[Dict[str, str]]:
        """获取对话历史"""
        if chat_id not in self.conversation_histories:
            return []
        
        messages = self.conversation_histories[chat_id]
        return messages[-max_messages:] if max_messages else messages
    
    def analyze_user_intent(self, user_message: str, chat_id: int) -> Dict[str, Any]:
        """分析用户意图和上下文"""
        context = self.get_travel_context(chat_id)
        conversation_history = self.get_conversation_history(chat_id, 5)
        
        intent = {
            "action": "unknown",
            "target_day": None,
            "target_activity": None,
            "is_update_request": False,
            "is_new_plan_request": False,
            "context_available": bool(context.current_plan_id),
            "needs_clarification": False
        }
        
        # 分析用户消息
        message_lower = user_message.lower()
        
        # 检测是否是更新请求
        update_keywords = ["加入", "添加", "加到", "加进", "加入", "加上", "add", "include"]
        if any(keyword in message_lower for keyword in update_keywords):
            intent["action"] = "add_activity"
            intent["is_update_request"] = True
            
            # 提取目标天数
            day_patterns = [
                r"第(\d+)天",
                r"day\s*(\d+)",
                r"第一天",
                r"第二天", 
                r"第三天",
                r"第四天",
                r"第五天"
            ]
            
            for pattern in day_patterns:
                match = re.search(pattern, user_message)
                if match:
                    if "第一" in pattern:
                        intent["target_day"] = 1
                    elif "第二" in pattern:
                        intent["target_day"] = 2
                    elif "第三" in pattern:
                        intent["target_day"] = 3
                    elif "第四" in pattern:
                        intent["target_day"] = 4
                    elif "第五" in pattern:
                        intent["target_day"] = 5
                    else:
                        intent["target_day"] = int(match.group(1))
                    break
            
            # 提取目标活动/地点
            # 移除常见的连接词和标点
            clean_message = re.sub(r'[，。！？,\.!?]', '', user_message)
            words = clean_message.split()
            
            # 寻找地点名称（简单实现）
            location_keywords = ["涩谷", "涉谷", "shibuya", "浅草", "asakusa", "秋叶原", "akihabara", 
                               "新宿", "shinjuku", "原宿", "harajuku", "上野", "ueno"]
            
            for word in words:
                if word in location_keywords:
                    intent["target_activity"] = word
                    break
        
        # 检测是否是新建计划请求
        new_plan_keywords = ["规划", "计划", "安排", "行程", "plan", "itinerary", "trip"]
        if any(keyword in message_lower for keyword in new_plan_keywords) and not intent["is_update_request"]:
            intent["action"] = "create_plan"
            intent["is_new_plan_request"] = True
        
        # 检测是否需要澄清
        if intent["is_update_request"] and not context.current_plan_id:
            intent["needs_clarification"] = True
            intent["clarification_message"] = "请先创建一个旅行计划，然后再进行修改。"
        
        if intent["is_update_request"] and not intent["target_day"]:
            intent["needs_clarification"] = True
            intent["clarification_message"] = "请指定要修改第几天的行程。"
        
        return intent
    
    def build_context_prompt(self, user_message: str, chat_id: int) -> str:
        """构建上下文提示"""
        context = self.get_travel_context(chat_id)
        conversation_history = self.get_conversation_history(chat_id, 5)
        intent = self.analyze_user_intent(user_message, chat_id)
        
        prompt_parts = []
        
        # 添加当前旅行计划信息
        if context.current_plan_id:
            prompt_parts.append(f"当前旅行计划信息：")
            prompt_parts.append(f"- 计划ID: {context.current_plan_id}")
            prompt_parts.append(f"- 计划标题: {context.current_plan_title}")
            prompt_parts.append(f"- 目的地: {context.current_destination}")
            
            # 添加当前行程详情
            if context.current_itinerary and "itinerary" in context.current_itinerary:
                prompt_parts.append(f"- 当前行程安排：")
                for i, day in enumerate(context.current_itinerary["itinerary"], 1):
                    day_theme = day.get("theme", f"第{i}天")
                    activities = day.get("activities", [])
                    activity_names = [act.get("name", "") for act in activities]
                    prompt_parts.append(f"  {day_theme}: {', '.join(activity_names)}")
        
        # 添加对话历史
        if conversation_history:
            prompt_parts.append(f"\n最近的对话历史：")
            for msg in conversation_history[-3:]:  # 只取最近3条
                role = "用户" if msg["role"] == "user" else "助手"
                content = msg["content"][:100] + "..." if len(msg["content"]) > 100 else msg["content"]
                prompt_parts.append(f"- {role}: {content}")
        
        # 添加用户意图分析
        if intent["is_update_request"]:
            prompt_parts.append(f"\n用户意图分析：")
            prompt_parts.append(f"- 操作类型: 添加活动到行程")
            if intent["target_day"]:
                prompt_parts.append(f"- 目标天数: 第{intent['target_day']}天")
            if intent["target_activity"]:
                prompt_parts.append(f"- 目标活动: {intent['target_activity']}")
        
        return "\n".join(prompt_parts)
    
    def get_enhanced_system_prompt(self, user_message: str, chat_id: int) -> str:
        """获取增强的系统提示"""
        context_prompt = self.build_context_prompt(user_message, chat_id)
        intent = self.analyze_user_intent(user_message, chat_id)
        
        base_prompt = """你是一个专业的旅行规划助手。请根据用户的需求和上下文信息，提供准确的旅行规划服务。

重要提示：
1. 活动类型必须使用以下英文枚举值之一：sightseeing, adventure, cultural, food, relaxation, shopping, nightlife, nature
2. 每个行程天必须包含estimated_cost字段
3. 使用提供的函数来生成结构化的旅行计划数据
4. 根据用户消息的语言习惯生成相应语言的内容
5. 仔细分析用户的请求，理解上下文和意图

上下文信息：
{context_prompt}

请根据以上上下文信息，准确理解用户的意图并提供相应的服务。"""

        # 如果是更新请求，添加特殊指导
        if intent["is_update_request"]:
            base_prompt += """

更新请求特殊指导：
- 如果用户要求"加入"或"添加"某个活动到某一天，请保持该天的其他活动不变，只添加新活动
- 不要删除现有的活动，只是在现有基础上增加
- 保持原有的行程结构和时间安排
- 确保新添加的活动与当天主题相符"""

        return base_prompt.format(context_prompt=context_prompt)
    
    def clear_context(self, chat_id: int):
        """清除上下文"""
        if chat_id in self.travel_contexts:
            del self.travel_contexts[chat_id]
        if chat_id in self.conversation_histories:
            del self.conversation_histories[chat_id]
        logger.info(f"Cleared context for chat {chat_id}")


# 全局上下文管理器实例
context_manager = ContextManager()





