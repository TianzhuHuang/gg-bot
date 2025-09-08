"""
LangGraph 状态定义和类型
定义旅行规划系统的完整状态结构
"""
from typing import Dict, List, Any, Optional, TypedDict, Annotated
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field
from app.models.travel_plan import (
    Transportation, Activity, DayItinerary, TravelPlan as BaseTravelPlan, 
    TravelType, BudgetLevel, ActivityType
)


class MessageRole(str, Enum):
    """消息角色枚举"""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class TravelIntent(str, Enum):
    """旅行意图枚举"""
    CREATE_PLAN = "create_plan"
    UPDATE_PLAN = "update_plan"
    QUERY_PLAN = "query_plan"
    DELETE_PLAN = "delete_plan"
    UNKNOWN = "unknown"


class PatchOperation(str, Enum):
    """补丁操作类型"""
    ADD = "add"
    REMOVE = "remove"
    REPLACE = "replace"
    MOVE = "move"


class ConversationMessage(BaseModel):
    """对话消息模型"""
    role: MessageRole = Field(..., description="消息角色")
    content: str = Field(..., description="消息内容")
    timestamp: datetime = Field(default_factory=datetime.now, description="时间戳")


class TravelContext(BaseModel):
    """旅行上下文模型"""
    chat_id: int = Field(..., description="聊天ID")
    current_plan_id: Optional[str] = Field(None, description="当前计划ID")
    destination: Optional[str] = Field(None, description="目的地")
    conversation_history: List[ConversationMessage] = Field(default_factory=list, description="对话历史")
    user_preferences: Dict[str, Any] = Field(default_factory=dict, description="用户偏好")


class GraphConfig(BaseModel):
    """图配置类"""
    max_retries: int = Field(default=2, description="最大重试次数")
    timeout: int = Field(default=30, description="超时时间（秒）")
    enable_memory: bool = Field(default=True, description="是否启用记忆功能")
    checkpoint_enabled: bool = Field(default=True, description="是否启用检查点功能")


class LangGraphState(TypedDict):
    """LangGraph状态定义"""
    chat_id: int
    user_message: str
    travel_context: Optional[TravelContext]
    travel_plan: Optional[BaseTravelPlan]
    intent: Optional[TravelIntent]
    natural_response: Optional[str]
    error_message: Optional[str]
    retry_count: int