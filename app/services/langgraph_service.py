"""
LangGraph 服务集成
将 LangGraph 集成到现有的旅行规划系统中
"""
import logging
from typing import Dict, Any, Optional, Tuple
from datetime import datetime

from app.services.langgraph_builder import LangGraphBuilder
from app.services.langgraph_state import GraphConfig
from app.models.travel_plan import TravelPlan
from app.services.plan_storage import plan_storage
from app.services.file_storage import file_storage
from app.services.context_manager import context_manager
from app.services.state_manager import state_manager
from app.models.travel_plan import TravelType, BudgetLevel

logger = logging.getLogger(__name__)


class LangGraphService:
    """LangGraph 服务类"""
    
    def __init__(self):
        """初始化 LangGraph 服务"""
        self.logger = logger
        
        # 创建图配置
        self.config = GraphConfig(
            max_retries=2,  # 减少重试次数
            timeout=30,
            enable_memory=True,
            checkpoint_enabled=True
        )
        
        # 创建图构建器
        self.graph_builder = LangGraphBuilder(self.config)
        
        self.logger.info("LangGraph 服务初始化完成")
    
    async def process_travel_request(self, user_message: str, chat_id: int, 
                                   conversation_history: Optional[list] = None) -> Tuple[str, Optional[TravelPlan]]:
        """
        处理旅行请求
        
        Args:
            user_message: 用户消息
            chat_id: 聊天ID
            conversation_history: 对话历史
            
        Returns:
            (自然语言响应, 更新后的旅行计划)
        """
        self.logger.info(f"处理旅行请求: {user_message[:50]}...")
        
        try:
            # 获取当前计划
            current_plan = await self._get_current_plan(chat_id)
            
            # 获取旅行上下文
            travel_context = await self._get_travel_context(chat_id, conversation_history)
            
            # 使用 LangGraph 处理消息
            result = self.graph_builder.process_message(
                user_message=user_message,
                chat_id=chat_id,
                current_plan=current_plan.dict() if current_plan else None,
                travel_context=travel_context
            )
            
            # 检查处理结果
            if not result["success"]:
                self.logger.error(f"LangGraph 处理失败: {result.get('error_message', '未知错误')}")
                return result["natural_response"], None
            
            # 保存更新后的计划
            updated_plan = None
            if result["updated_plan"]:
                updated_plan = await self._save_updated_plan(result["updated_plan"], chat_id)
            
            # 更新上下文
            if updated_plan:
                await self._update_context(chat_id, updated_plan, travel_context)
            
            self.logger.info("旅行请求处理完成")
            return result["natural_response"], updated_plan
            
        except Exception as e:
            self.logger.error(f"处理旅行请求时发生错误: {e}")
            return f"❌ 处理请求时发生错误: {str(e)}", None
    
    async def _get_current_plan(self, chat_id: int) -> Optional[TravelPlan]:
        """
        获取当前旅行计划
        
        Args:
            chat_id: 聊天ID
            
        Returns:
            当前旅行计划或None
        """
        try:
            # 从计划存储中获取
            plan = plan_storage.get_plan_by_chat_id(chat_id)
            if plan:
                return plan
            
            # 从文件存储中获取
            plan = file_storage.get_plan_by_chat_id(chat_id)
            if plan:
                return plan
            
            return None
            
        except Exception as e:
            self.logger.error(f"获取当前计划失败: {e}")
            return None
    
    async def _get_travel_context(self, chat_id: int, 
                                conversation_history: Optional[list]) -> Dict[str, Any]:
        """
        获取旅行上下文
        
        Args:
            chat_id: 聊天ID
            conversation_history: 对话历史
            
        Returns:
            旅行上下文字典
        """
        try:
            # 从上下文管理器获取
            context = context_manager.get_travel_context(chat_id)
            
            # 转换为字典
            context_dict = {
                "current_plan_id": context.current_plan_id,
                "current_plan_title": context.current_plan_title,
                "current_destination": context.current_destination,
                "current_itinerary": context.current_itinerary,
                "last_mentioned_activities": context.last_mentioned_activities,
                "user_preferences": context.user_preferences,
                "conversation_history": conversation_history or []
            }
            
            return context_dict
            
        except Exception as e:
            self.logger.error(f"获取旅行上下文失败: {e}")
            return {}
    
    async def _save_updated_plan(self, plan_data: Dict[str, Any], chat_id: int) -> Optional[TravelPlan]:
        """
        保存更新后的计划
        
        Args:
            plan_data: 计划数据
            chat_id: 聊天ID
            
        Returns:
            保存后的旅行计划
        """
        try:
            # 创建 TravelPlan 对象
            travel_plan = TravelPlan(
                id=plan_data["id"],
                title=plan_data["title"],
                destination=plan_data["destination"],
                duration=plan_data["duration"],
                overview=plan_data["overview"],
                chat_id=chat_id,
                total_budget_estimate=plan_data.get("total_budget_estimate"),
                travel_type=TravelType.FAMILY,  # 默认家庭旅行
                budget_level=BudgetLevel.MODERATE,  # 默认中等预算
                group_size=3,  # 默认3人
                created_by="用户"
            )
            
            # 解析行程安排
            for day_data in plan_data.get("itinerary", []):
                from app.services.langgraph_state import DayPlan, Activity, ActivityType
                
                day_plan = DayPlan(
                    day=day_data["day"],
                    theme=day_data["theme"],
                    estimated_cost=day_data.get("estimated_cost")
                )
                
                # 解析活动
                for activity_data in day_data.get("activities", []):
                    activity = Activity(
                        name=activity_data["name"],
                        type=ActivityType(activity_data["type"]),
                        location=activity_data["location"],
                        duration=activity_data["duration"],
                        cost=activity_data.get("cost"),
                        description=activity_data.get("description"),
                        tips=activity_data.get("tips")
                    )
                    day_plan.activities.append(activity)
                
                travel_plan.itinerary.append(day_plan)
            
            # 保存到存储
            plan_storage.save_plan(travel_plan)
            file_storage.save_plan(travel_plan)
            
            # 创建或更新状态管理器
            if not state_manager.get_plan_state(travel_plan.id):
                state_manager.create_plan_state(travel_plan.dict(), chat_id)
            else:
                state_manager.update_plan_state(travel_plan.id, travel_plan.dict())
            
            self.logger.info(f"已保存更新后的计划: {travel_plan.id}")
            return travel_plan
            
        except Exception as e:
            self.logger.error(f"保存更新后的计划失败: {e}")
            return None
    
    async def _update_context(self, chat_id: int, updated_plan: TravelPlan, 
                            travel_context: Dict[str, Any]):
        """
        更新上下文
        
        Args:
            chat_id: 聊天ID
            updated_plan: 更新后的计划
            travel_context: 旅行上下文
        """
        try:
            # 更新上下文管理器
            context_manager.update_travel_context(
                chat_id=chat_id,
                plan_id=updated_plan.id,
                destination=updated_plan.destination
            )
            
            # 更新对话历史
            if "conversation_history" in travel_context:
                for msg in travel_context["conversation_history"]:
                    context_manager.add_conversation_message(
                        chat_id=chat_id,
                        role=msg["role"],
                        content=msg["content"],
                        metadata=msg.get("metadata")
                    )
            
            self.logger.info(f"已更新上下文: {chat_id}")
            
        except Exception as e:
            self.logger.error(f"更新上下文失败: {e}")
    
    def get_graph_info(self) -> Dict[str, Any]:
        """
        获取图信息
        
        Returns:
            图信息字典
        """
        try:
            return self.graph_builder.get_node_info()
        except Exception as e:
            self.logger.error(f"获取图信息失败: {e}")
            return {"error": str(e)}
    
    def get_graph_visualization(self) -> str:
        """
        获取图可视化
        
        Returns:
            图的Mermaid格式字符串
        """
        try:
            return self.graph_builder.get_graph_visualization()
        except Exception as e:
            self.logger.error(f"获取图可视化失败: {e}")
            return "无法生成图可视化"
    
    def reset_session(self, session_id: str) -> bool:
        """
        重置会话
        
        Args:
            session_id: 会话ID
            
        Returns:
            是否重置成功
        """
        try:
            return self.graph_builder.reset_state(session_id)
        except Exception as e:
            self.logger.error(f"重置会话失败: {e}")
            return False
    
    def get_processing_stats(self) -> Dict[str, Any]:
        """
        获取处理统计信息
        
        Returns:
            统计信息字典
        """
        try:
            return {
                "config": self.config.dict(),
                "graph_info": self.get_graph_info(),
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            self.logger.error(f"获取处理统计信息失败: {e}")
            return {"error": str(e)}


# 创建全局实例
langgraph_service = LangGraphService()
