"""
稳健的LLM服务 - 集成双通道输出、JSON修复、DSL和状态机
实现稳健的LLM数据输出架构
"""
import logging
from typing import Dict, Any, Optional, Tuple, List
from app.prompts.dual_channel_prompts import (
    DUAL_CHANNEL_PLAN_PROMPT,
    DUAL_CHANNEL_FLIGHT_PROMPT,
    DUAL_CHANNEL_ITINERARY_PROMPT
)
from app.utils.robust_json_parser import robust_json_parser
from app.utils.travel_dsl import travel_dsl, generate_dsl_prompt
from app.services.langgraph_state_machine import travel_state_machine
from app.services.llm_service import LLMService

logger = logging.getLogger(__name__)


class RobustLLMService:
    """稳健的LLM服务，集成多种容错机制"""
    
    def __init__(self):
        self.llm_service = LLMService()
        self.json_parser = robust_json_parser
        self.dsl_parser = travel_dsl
        self.state_machine = travel_state_machine
        self.max_retries = 3
    
    async def process_travel_request(
        self, 
        user_input: str, 
        context: Dict[str, Any] = None,
        use_state_machine: bool = True
    ) -> Dict[str, Any]:
        """
        处理旅行请求，使用稳健的架构
        
        Args:
            user_input: 用户输入
            context: 上下文信息
            use_state_machine: 是否使用状态机
            
        Returns:
            处理结果
        """
        try:
            if use_state_machine:
                # 使用状态机处理
                result = self.state_machine.process_request(user_input, context)
                return result
            else:
                # 使用传统方式处理
                return await self._process_with_dual_channel(user_input, context)
                
        except Exception as e:
            logger.error(f"Error in robust LLM service: {e}")
            return self._create_error_response(str(e))
    
    async def _process_with_dual_channel(
        self, 
        user_input: str, 
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """使用双通道输出处理请求"""
        try:
            # 选择合适的提示词
            prompt = self._select_prompt(user_input)
            
            # 调用LLM
            response = await self.llm_service.generate_response(
                prompt + f"\n\n用户请求：{user_input}",
                context=context
            )
            
            # 解析双通道响应
            natural_response, structured_data = self.json_parser.parse_dual_channel_response(response)
            
            return {
                "natural_response": natural_response,
                "structured_data": structured_data or {},
                "confidence": 0.9,
                "intent": self._extract_intent(user_input),
                "success": True
            }
            
        except Exception as e:
            logger.error(f"Error in dual channel processing: {e}")
            return self._create_error_response(str(e))
    
    def _select_prompt(self, user_input: str) -> str:
        """根据用户输入选择合适的提示词"""
        user_input_lower = user_input.lower()
        
        if any(keyword in user_input_lower for keyword in ["航班", "flight", "机票", "airline"]):
            return DUAL_CHANNEL_FLIGHT_PROMPT
        elif any(keyword in user_input_lower for keyword in ["行程", "itinerary", "计划", "规划", "景点"]):
            return DUAL_CHANNEL_ITINERARY_PROMPT
        else:
            return DUAL_CHANNEL_PLAN_PROMPT
    
    def _extract_intent(self, user_input: str) -> str:
        """提取用户意图"""
        user_input_lower = user_input.lower()
        
        if any(keyword in user_input_lower for keyword in ["航班", "flight", "机票"]):
            return "flight"
        elif any(keyword in user_input_lower for keyword in ["行程", "itinerary", "计划"]):
            return "itinerary"
        elif any(keyword in user_input_lower for keyword in ["去", "到", "visit", "travel"]):
            return "travel_planning"
        else:
            return "general"
    
    async def process_with_dsl_fallback(
        self, 
        user_input: str, 
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        使用DSL作为fallback的处理方式
        
        Args:
            user_input: 用户输入
            context: 上下文信息
            
        Returns:
            处理结果
        """
        try:
            # 首先生成DSL命令
            dsl_prompt = generate_dsl_prompt(user_input)
            
            # 调用LLM生成DSL
            dsl_response = await self.llm_service.generate_response(dsl_prompt, context=context)
            
            # 解析DSL命令
            structured_data = self.dsl_parser.parse_dsl_commands(dsl_response)
            
            # 生成自然语言响应
            natural_response = self._generate_natural_response_from_dsl(structured_data)
            
            return {
                "natural_response": natural_response,
                "structured_data": structured_data,
                "confidence": 0.8,
                "intent": "dsl_generated",
                "success": True
            }
            
        except Exception as e:
            logger.error(f"Error in DSL fallback processing: {e}")
            return self._create_error_response(str(e))
    
    def _generate_natural_response_from_dsl(self, dsl_data: Dict[str, Any]) -> str:
        """从DSL数据生成自然语言响应"""
        try:
            trip_info = dsl_data.get("trip_info", {})
            destination = trip_info.get("destination", "目的地")
            duration = trip_info.get("duration", "待定")
            
            response = f"我为您规划了一个{destination}{duration}的旅行计划。"
            
            if dsl_data.get("flights"):
                response += f"\n\n已为您安排了航班信息。"
            
            if dsl_data.get("hotels"):
                response += f"\n\n已为您推荐了住宿选择。"
            
            if dsl_data.get("itinerary"):
                response += f"\n\n详细的行程安排已制定完成。"
            
            return response
            
        except Exception as e:
            logger.error(f"Error generating natural response from DSL: {e}")
            return "我为您制定了旅行计划，详细信息请查看结构化数据。"
    
    async def process_with_retry(
        self, 
        user_input: str, 
        context: Dict[str, Any] = None,
        retry_strategies: List[str] = None
    ) -> Dict[str, Any]:
        """
        带重试机制的处理
        
        Args:
            user_input: 用户输入
            context: 上下文信息
            retry_strategies: 重试策略列表
            
        Returns:
            处理结果
        """
        if retry_strategies is None:
            retry_strategies = ["state_machine", "dual_channel", "dsl_fallback"]
        
        last_error = None
        
        for strategy in retry_strategies:
            try:
                logger.info(f"Trying strategy: {strategy}")
                
                if strategy == "state_machine":
                    result = self.state_machine.process_request(user_input, context)
                elif strategy == "dual_channel":
                    result = await self._process_with_dual_channel(user_input, context)
                elif strategy == "dsl_fallback":
                    result = await self.process_with_dsl_fallback(user_input, context)
                else:
                    continue
                
                if result.get("success", False):
                    logger.info(f"Strategy {strategy} succeeded")
                    return result
                
            except Exception as e:
                logger.error(f"Strategy {strategy} failed: {e}")
                last_error = e
                continue
        
        # 所有策略都失败
        logger.error("All strategies failed")
        return self._create_error_response(str(last_error) if last_error else "All processing strategies failed")
    
    def _create_error_response(self, error_message: str) -> Dict[str, Any]:
        """创建错误响应"""
        return {
            "natural_response": "抱歉，处理您的请求时遇到了问题。请重新描述您的需求，我会尽力为您提供帮助。",
            "structured_data": {},
            "confidence": 0.0,
            "intent": "error",
            "success": False,
            "error": error_message
        }
    
    async def validate_and_repair_json(self, json_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证和修复JSON数据
        
        Args:
            json_data: 需要验证的JSON数据
            
        Returns:
            修复后的JSON数据
        """
        try:
            # 基本验证
            if not isinstance(json_data, dict):
                return {}
            
            # 检查必需字段
            required_fields = ["trip_info", "itinerary"]
            for field in required_fields:
                if field not in json_data:
                    json_data[field] = self._get_default_field_value(field)
            
            # 验证行程数据
            if "itinerary" in json_data:
                json_data["itinerary"] = self._validate_itinerary(json_data["itinerary"])
            
            # 验证航班数据
            if "flights" in json_data:
                json_data["flights"] = self._validate_flights(json_data["flights"])
            
            return json_data
            
        except Exception as e:
            logger.error(f"Error validating and repairing JSON: {e}")
            return json_data
    
    def _get_default_field_value(self, field: str) -> Any:
        """获取字段的默认值"""
        defaults = {
            "trip_info": {
                "title": "旅行计划",
                "destination": "未知目的地",
                "duration": "待定",
                "travel_type": "family",
                "budget_level": "moderate",
                "overview": "详细信息请参考原始回复"
            },
            "itinerary": [],
            "flights": [],
            "hotels": [],
            "meals": [],
            "transportation": []
        }
        return defaults.get(field, {})
    
    def _validate_itinerary(self, itinerary: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """验证行程数据"""
        if not isinstance(itinerary, list):
            return []
        
        validated = []
        for day in itinerary:
            if isinstance(day, dict):
                # 确保必需字段存在
                if "day" not in day:
                    day["day"] = len(validated) + 1
                if "theme" not in day:
                    day["theme"] = f"第{day['day']}天活动"
                if "activities" not in day:
                    day["activities"] = []
                
                validated.append(day)
        
        return validated
    
    def _validate_flights(self, flights: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """验证航班数据"""
        if not isinstance(flights, list):
            return []
        
        validated = []
        for flight in flights:
            if isinstance(flight, dict):
                # 确保必需字段存在
                if "flight_number" not in flight:
                    flight["flight_number"] = "待定"
                if "departure_airport" not in flight:
                    flight["departure_airport"] = "待定"
                if "arrival_airport" not in flight:
                    flight["arrival_airport"] = "待定"
                
                validated.append(flight)
        
        return validated


# 全局实例
robust_llm_service = RobustLLMService()
