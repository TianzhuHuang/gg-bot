"""
LangGraph状态机管控
使用状态机来管控LLM输出格式，减少格式漂移
"""
import logging
from typing import Dict, Any, List, Optional, TypedDict, Annotated
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from app.prompts.dual_channel_prompts import (
    DUAL_CHANNEL_PLAN_PROMPT,
    DUAL_CHANNEL_FLIGHT_PROMPT, 
    DUAL_CHANNEL_ITINERARY_PROMPT
)
from app.utils.robust_json_parser import robust_json_parser
from app.utils.travel_dsl import travel_dsl

logger = logging.getLogger(__name__)


class TravelState(TypedDict):
    """旅行规划状态"""
    messages: Annotated[List[BaseMessage], add_messages]
    user_input: str
    intent: str
    extracted_info: Dict[str, Any]
    natural_response: str
    structured_data: Dict[str, Any]
    confidence: float
    error_count: int
    max_retries: int


class TravelStateMachine:
    """旅行规划状态机"""
    
    def __init__(self):
        self.graph = self._build_graph()
        self.max_retries = 3
    
    def _build_graph(self) -> StateGraph:
        """构建状态机图"""
        workflow = StateGraph(TravelState)
        
        # 添加节点
        workflow.add_node("intent_classification", self._classify_intent)
        workflow.add_node("flight_planning", self._handle_flight_planning)
        workflow.add_node("itinerary_planning", self._handle_itinerary_planning)
        workflow.add_node("general_planning", self._handle_general_planning)
        workflow.add_node("error_handling", self._handle_error)
        workflow.add_node("response_formatting", self._format_response)
        
        # 设置入口点
        workflow.set_entry_point("intent_classification")
        
        # 添加条件边
        workflow.add_conditional_edges(
            "intent_classification",
            self._route_by_intent,
            {
                "flight": "flight_planning",
                "itinerary": "itinerary_planning", 
                "general": "general_planning",
                "error": "error_handling"
            }
        )
        
        # 添加直接边
        workflow.add_edge("flight_planning", "response_formatting")
        workflow.add_edge("itinerary_planning", "response_formatting")
        workflow.add_edge("general_planning", "response_formatting")
        workflow.add_edge("error_handling", "response_formatting")
        workflow.add_edge("response_formatting", END)
        
        return workflow.compile()
    
    def process_request(self, user_input: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        处理用户请求
        
        Args:
            user_input: 用户输入
            context: 上下文信息
            
        Returns:
            处理结果
        """
        try:
            # 初始化状态
            initial_state = TravelState(
                messages=[HumanMessage(content=user_input)],
                user_input=user_input,
                intent="",
                extracted_info={},
                natural_response="",
                structured_data={},
                confidence=0.0,
                error_count=0,
                max_retries=self.max_retries
            )
            
            # 运行状态机
            result = self.graph.invoke(initial_state)
            
            return {
                "natural_response": result.get("natural_response", ""),
                "structured_data": result.get("structured_data", {}),
                "confidence": result.get("confidence", 0.0),
                "intent": result.get("intent", ""),
                "success": True
            }
            
        except Exception as e:
            logger.error(f"Error processing request in state machine: {e}")
            return {
                "natural_response": "抱歉，处理您的请求时遇到了问题。请稍后重试。",
                "structured_data": {},
                "confidence": 0.0,
                "intent": "error",
                "success": False,
                "error": str(e)
            }
    
    def _classify_intent(self, state: TravelState) -> TravelState:
        """意图分类节点"""
        try:
            user_input = state["user_input"]
            
            # 简单的关键词匹配（实际应用中可以使用更复杂的NLP模型）
            if any(keyword in user_input.lower() for keyword in ["航班", "flight", "机票", "airline"]):
                state["intent"] = "flight"
            elif any(keyword in user_input.lower() for keyword in ["行程", "itinerary", "计划", "规划", "景点", "attraction"]):
                state["intent"] = "itinerary"
            elif any(keyword in user_input.lower() for keyword in ["去", "到", "visit", "travel", "旅行", "旅游"]):
                state["intent"] = "general"
            else:
                state["intent"] = "general"
            
            state["confidence"] = 0.9
            
            return state
            
        except Exception as e:
            logger.error(f"Error in intent classification: {e}")
            state["intent"] = "error"
            state["error_count"] += 1
            return state
    
    def _route_by_intent(self, state: TravelState) -> str:
        """根据意图路由"""
        intent = state.get("intent", "general")
        error_count = state.get("error_count", 0)
        
        if error_count >= state.get("max_retries", 3):
            return "error"
        
        return intent
    
    def _handle_flight_planning(self, state: TravelState) -> TravelState:
        """处理航班规划"""
        try:
            user_input = state["user_input"]
            
            # 使用航班规划提示词
            prompt = DUAL_CHANNEL_FLIGHT_PROMPT + f"\n\n用户请求：{user_input}"
            
            # 这里应该调用LLM，暂时使用模拟响应
            mock_response = self._generate_mock_flight_response(user_input)
            
            # 解析双通道响应
            natural_response, structured_data = robust_json_parser.parse_dual_channel_response(mock_response)
            
            state["natural_response"] = natural_response
            state["structured_data"] = structured_data or {}
            state["confidence"] = 0.95
            
            return state
            
        except Exception as e:
            logger.error(f"Error in flight planning: {e}")
            state["error_count"] += 1
            return state
    
    def _handle_itinerary_planning(self, state: TravelState) -> TravelState:
        """处理行程规划"""
        try:
            user_input = state["user_input"]
            
            # 使用行程规划提示词
            prompt = DUAL_CHANNEL_ITINERARY_PROMPT + f"\n\n用户请求：{user_input}"
            
            # 这里应该调用LLM，暂时使用模拟响应
            mock_response = self._generate_mock_itinerary_response(user_input)
            
            # 解析双通道响应
            natural_response, structured_data = robust_json_parser.parse_dual_channel_response(mock_response)
            
            state["natural_response"] = natural_response
            state["structured_data"] = structured_data or {}
            state["confidence"] = 0.9
            
            return state
            
        except Exception as e:
            logger.error(f"Error in itinerary planning: {e}")
            state["error_count"] += 1
            return state
    
    def _handle_general_planning(self, state: TravelState) -> TravelState:
        """处理一般规划"""
        try:
            user_input = state["user_input"]
            
            # 使用一般规划提示词
            prompt = DUAL_CHANNEL_PLAN_PROMPT + f"\n\n用户请求：{user_input}"
            
            # 这里应该调用LLM，暂时使用模拟响应
            mock_response = self._generate_mock_general_response(user_input)
            
            # 解析双通道响应
            natural_response, structured_data = robust_json_parser.parse_dual_channel_response(mock_response)
            
            state["natural_response"] = natural_response
            state["structured_data"] = structured_data or {}
            state["confidence"] = 0.85
            
            return state
            
        except Exception as e:
            logger.error(f"Error in general planning: {e}")
            state["error_count"] += 1
            return state
    
    def _handle_error(self, state: TravelState) -> TravelState:
        """错误处理"""
        state["natural_response"] = "抱歉，处理您的请求时遇到了问题。请重新描述您的需求。"
        state["structured_data"] = {}
        state["confidence"] = 0.0
        return state
    
    def _format_response(self, state: TravelState) -> TravelState:
        """格式化响应"""
        # 确保响应格式正确
        if not state.get("natural_response"):
            state["natural_response"] = "我理解您的需求，正在为您处理..."
        
        if not state.get("structured_data"):
            state["structured_data"] = {}
        
        return state
    
    def _generate_mock_flight_response(self, user_input: str) -> str:
        """生成模拟航班响应（用于测试）"""
        return '''[自然语言回复]
我为您找到了几个不错的航班选择：

**方案A - 全日空 (ANA)**
- 去程：NH 968，上海浦东 10:20 → 东京羽田 14:00
- 回程：NH 969，东京羽田 17:00 → 上海浦东 20:15
- 价格：约2500-3500元

**方案B - 中国东方航空**
- 去程：MU 501，上海浦东 09:00 → 东京成田 12:40
- 回程：MU 502，东京成田 19:15 → 上海浦东 22:00
- 价格：约2200-3000元

---
[结构化JSON，仅供系统使用]
{
  "flight_options": [
    {
      "option_id": "A",
      "airline": "全日空 (ANA)",
      "description": "舒适的航空公司，服务优质",
      "outbound": {
        "flight_number": "NH 968",
        "departure_airport": "上海浦东国际机场",
        "departure_code": "PVG",
        "departure_time": "10:20",
        "arrival_airport": "东京羽田机场",
        "arrival_code": "HND",
        "arrival_time": "14:00"
      },
      "return": {
        "flight_number": "NH 969",
        "departure_airport": "东京羽田机场",
        "departure_code": "HND",
        "departure_time": "17:00",
        "arrival_airport": "上海浦东国际机场",
        "arrival_code": "PVG",
        "arrival_time": "20:15"
      },
      "price_range": "2500-3500元",
      "recommendations": ["建议提前在线购票", "选择靠窗座位欣赏风景"]
    }
  ],
  "booking_advice": ["建议提前2-3周预订", "避开节假日高峰期"],
  "follow_up": "请选择您喜欢的航班方案"
}'''
    
    def _generate_mock_itinerary_response(self, user_input: str) -> str:
        """生成模拟行程响应（用于测试）"""
        return '''[自然语言回复]
我为您精心规划了一个东京3天家庭游行程！这个行程特别适合带孩子出行，包含了迪士尼乐园、浅草寺、上野公园等经典景点。

---
[结构化JSON，仅供系统使用]
{
  "trip_info": {
    "title": "东京家庭3日游",
    "destination": "东京",
    "duration": "3天",
    "travel_type": "family",
    "budget_level": "moderate",
    "overview": "适合家庭的东京3日游，包含迪士尼乐园、传统文化体验和现代都市探索"
  },
  "itinerary": [
    {
      "day": 1,
      "theme": "迪士尼乐园冒险",
      "activities": [
        {
          "name": "东京迪士尼乐园",
          "type": "sightseeing",
          "location": "千叶县浦安市舞浜1-1",
          "duration": "9:00-22:00",
          "cost": "8000日元/人",
          "description": "在东京迪士尼乐园中享受一天的游乐设施与表演，适合全家大小",
          "tips": "建议提前在线购票以避免排长队",
          "booking_required": true
        }
      ],
      "meals": [],
      "transportation": [],
      "estimated_cost": "10000日元/人",
      "tips": "早到能享受更多设施，记得查看游乐设施等待时间"
    }
  ],
  "total_budget_estimate": "60000日元/家庭",
  "packing_list": ["舒适步行鞋", "雨伞", "充电宝", "相机"],
  "local_tips": ["学习基本日语礼貌用语", "准备现金，很多地方不支持信用卡"],
  "emergency_info": {
    "emergency_contacts": "110(警察) 119(消防/救护)",
    "hospital_info": "东京都立广尾医院：03-3444-1181"
  }
}'''
    
    def _generate_mock_general_response(self, user_input: str) -> str:
        """生成模拟一般响应（用于测试）"""
        return '''[自然语言回复]
我理解您的旅行需求，正在为您制定详细的旅行计划。让我为您提供一些建议和选择。

---
[结构化JSON，仅供系统使用]
{
  "intent": "create_plan",
  "fine_grained_intents": ["travel_planning"],
  "extracted_info": {
    "destination": "东京",
    "duration": "3天",
    "travel_type": "family",
    "budget_level": "moderate"
  },
  "follow_up_questions": ["请问您的具体出行日期？", "大概几个人出行？"],
  "confidence": 0.85
}'''


# 全局实例
travel_state_machine = TravelStateMachine()



