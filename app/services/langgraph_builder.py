"""
LangGraph 图构建器
构建和管理旅行规划系统的 LangGraph 工作流
"""
import logging
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime
import uuid

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import ToolNode

from app.services.langgraph_state import LangGraphState, TravelIntent, GraphConfig
from app.services.langgraph_nodes import LangGraphNodes

logger = logging.getLogger(__name__)


class LangGraphBuilder:
    """LangGraph 图构建器类"""
    
    def __init__(self, config: Optional[GraphConfig] = None):
        """
        初始化图构建器
        
        Args:
            config: 图配置，如果为None则使用默认配置
        """
        self.config = config or GraphConfig()
        self.nodes = LangGraphNodes()
        self.logger = logger
        
        # 创建内存检查点
        self.checkpointer = MemorySaver() if self.config.checkpoint_enabled else None
        
        # 构建图
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """
        构建 LangGraph 状态图
        
        Returns:
            构建好的 StateGraph 对象
        """
        self.logger.info("开始构建 LangGraph 状态图")
        
        # 创建状态图
        workflow = StateGraph(LangGraphState)
        
        # 添加节点
        workflow.add_node("intent_analysis", self.nodes.intent_analysis_node)
        workflow.add_node("context_retrieval", self.nodes.context_retrieval_node)
        workflow.add_node("plan_creation", self.nodes.plan_creation_node)
        workflow.add_node("plan_update", self.nodes.plan_update_node)
        workflow.add_node("error_handling", self.nodes.error_handling_node)
        workflow.add_node("response_generation", self.nodes.response_generation_node)
        
        # 设置入口点
        workflow.set_entry_point("intent_analysis")
        
        # 添加条件边
        workflow.add_conditional_edges(
            "intent_analysis",
            self._route_after_intent_analysis,
            {
                "context_retrieval": "context_retrieval",
                "error_handling": "error_handling",
                "end": END
            }
        )
        
        workflow.add_conditional_edges(
            "context_retrieval",
            self._route_after_context_retrieval,
            {
                "plan_creation": "plan_creation",
                "plan_update": "plan_update",
                "error_handling": "error_handling",
                "end": END
            }
        )
        
        workflow.add_conditional_edges(
            "plan_creation",
            self._route_after_plan_creation,
            {
                "response_generation": "response_generation",
                "error_handling": "error_handling",
                "end": END
            }
        )
        
        workflow.add_conditional_edges(
            "plan_update",
            self._route_after_plan_update,
            {
                "response_generation": "response_generation",
                "error_handling": "error_handling",
                "end": END
            }
        )
        
        workflow.add_conditional_edges(
            "error_handling",
            self._route_after_error_handling,
            {
                "intent_analysis": "intent_analysis",  # 重试
                "response_generation": "response_generation",
                "end": END
            }
        )
        
        workflow.add_conditional_edges(
            "response_generation",
            self._route_after_response_generation,
            {
                "end": END
            }
        )
        
        # 编译图
        if self.checkpointer:
            compiled_graph = workflow.compile(checkpointer=self.checkpointer)
        else:
            compiled_graph = workflow.compile()
        
        self.logger.info("LangGraph 状态图构建完成")
        return compiled_graph
    
    def _route_after_intent_analysis(self, state: LangGraphState) -> str:
        """
        意图分析后的路由决策
        
        Args:
            state: 当前状态
            
        Returns:
            下一个节点名称
        """
        # 检查是否有错误
        if state.get("error_message"):
            return "error_handling"
        
        # 检查意图分析是否成功
        detected_intent = state.get("detected_intent")
        if not detected_intent or detected_intent == TravelIntent.UNKNOWN:
            return "error_handling"
        
        # 根据意图路由
        if detected_intent in [TravelIntent.CREATE_PLAN, TravelIntent.UPDATE_PLAN, 
                              TravelIntent.ADD_ACTIVITY, TravelIntent.REMOVE_ACTIVITY, 
                              TravelIntent.MODIFY_ACTIVITY]:
            return "context_retrieval"
        elif detected_intent == TravelIntent.QUERY_PLAN:
            return "response_generation"
        else:
            return "error_handling"
    
    def _route_after_context_retrieval(self, state: LangGraphState) -> str:
        """
        上下文检索后的路由决策
        
        Args:
            state: 当前状态
            
        Returns:
            下一个节点名称
        """
        # 检查是否有错误
        if state.get("error_message"):
            return "error_handling"
        
        # 检查是否有当前计划
        current_plan = state.get("current_plan")
        detected_intent = state.get("detected_intent")
        
        if detected_intent == TravelIntent.CREATE_PLAN:
            return "plan_creation"
        elif detected_intent in [TravelIntent.UPDATE_PLAN, TravelIntent.ADD_ACTIVITY, 
                                TravelIntent.REMOVE_ACTIVITY, TravelIntent.MODIFY_ACTIVITY]:
            if current_plan:
                return "plan_update"
            else:
                # 没有当前计划，但用户想要修改，创建新计划
                return "plan_creation"
        else:
            return "error_handling"
    
    def _route_after_plan_creation(self, state: LangGraphState) -> str:
        """
        计划创建后的路由决策
        
        Args:
            state: 当前状态
            
        Returns:
            下一个节点名称
        """
        # 检查是否有错误
        if state.get("error_message"):
            return "error_handling"
        
        # 检查是否创建成功
        updated_plan = state.get("updated_plan")
        if updated_plan:
            return "response_generation"
        else:
            return "error_handling"
    
    def _route_after_plan_update(self, state: LangGraphState) -> str:
        """
        计划更新后的路由决策
        
        Args:
            state: 当前状态
            
        Returns:
            下一个节点名称
        """
        # 检查是否有错误
        if state.get("error_message"):
            return "error_handling"
        
        # 检查是否更新成功
        updated_plan = state.get("updated_plan")
        if updated_plan:
            return "response_generation"
        else:
            return "error_handling"
    
    def _route_after_error_handling(self, state: LangGraphState) -> str:
        """
        错误处理后的路由决策
        
        Args:
            state: 当前状态
            
        Returns:
            下一个节点名称
        """
        retry_count = state.get("retry_count", 0)
        is_completed = state.get("is_completed", False)
        
        # 如果已经完成，直接生成响应
        if is_completed:
            return "response_generation"
        
        # 如果还有重试次数，回到意图分析
        if retry_count < self.config.max_retries:
            return "intent_analysis"
        else:
            # 重试次数用完，生成错误响应
            return "response_generation"
    
    def _route_after_response_generation(self, state: LangGraphState) -> str:
        """
        响应生成后的路由决策
        
        Args:
            state: 当前状态
            
        Returns:
            下一个节点名称
        """
        return "end"
    
    def process_message(self, user_message: str, chat_id: int, 
                       current_plan: Optional[Dict[str, Any]] = None,
                       travel_context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        处理用户消息
        
        Args:
            user_message: 用户消息
            chat_id: 聊天ID
            current_plan: 当前旅行计划
            travel_context: 旅行上下文
            
        Returns:
            处理结果
        """
        self.logger.info(f"开始处理用户消息: {user_message[:50]}...")
        
        try:
            # 构建初始状态
            initial_state = {
                "user_message": user_message,
                "chat_id": chat_id,
                "current_plan": current_plan,
                "travel_context": travel_context or {},
                "detected_intent": None,
                "intent_confidence": 0.0,
                "natural_response": "",
                "updated_plan": None,
                "patch_operations": [],
                "error_message": None,
                "retry_count": 0,
                "is_processing": True,
                "is_completed": False,
                "processing_steps": ["开始处理"],
                "session_id": str(uuid.uuid4()),
                "timestamp": datetime.now(),
                "metadata": {}
            }
            
            # 执行图
            config = {"configurable": {"thread_id": f"chat_{chat_id}"}}
            result = self.graph.invoke(initial_state, config=config)
            
            self.logger.info(f"消息处理完成: {result.get('is_completed', False)}")
            
            return {
                "success": result.get("is_completed", False),
                "natural_response": result.get("natural_response", ""),
                "updated_plan": result.get("updated_plan"),
                "patch_operations": result.get("patch_operations", []),
                "error_message": result.get("error_message"),
                "processing_steps": result.get("processing_steps", []),
                "metadata": result.get("metadata", {})
            }
            
        except Exception as e:
            self.logger.error(f"处理用户消息时发生错误: {e}")
            return {
                "success": False,
                "natural_response": f"❌ 处理消息时发生错误: {str(e)}",
                "updated_plan": None,
                "patch_operations": [],
                "error_message": str(e),
                "processing_steps": ["处理失败"],
                "metadata": {}
            }
    
    def get_graph_visualization(self) -> str:
        """
        获取图的可视化表示
        
        Returns:
            图的Mermaid格式字符串
        """
        try:
            return self.graph.get_graph().draw_mermaid()
        except Exception as e:
            self.logger.error(f"获取图可视化失败: {e}")
            return "无法生成图可视化"
    
    def get_node_info(self) -> Dict[str, Any]:
        """
        获取节点信息
        
        Returns:
            节点信息字典
        """
        try:
            graph_info = self.graph.get_graph()
            return {
                "nodes": list(graph_info.nodes.keys()),
                "edges": [(edge.source, edge.target) for edge in graph_info.edges],
                "config": self.config.dict()
            }
        except Exception as e:
            self.logger.error(f"获取节点信息失败: {e}")
            return {"error": str(e)}
    
    def reset_state(self, session_id: str) -> bool:
        """
        重置指定会话的状态
        
        Args:
            session_id: 会话ID
            
        Returns:
            是否重置成功
        """
        try:
            if self.checkpointer:
                # 清除检查点
                self.checkpointer.clear()
                self.logger.info(f"已重置会话状态: {session_id}")
                return True
            else:
                self.logger.warning("检查点未启用，无法重置状态")
                return False
        except Exception as e:
            self.logger.error(f"重置状态失败: {e}")
            return False
