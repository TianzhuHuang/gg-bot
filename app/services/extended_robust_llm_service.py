"""
扩展的稳健LLM服务 - 整合新的字段结构
支持用户偏好、动态预订、辅助模块和行程元信息
"""
import logging
from typing import Dict, Any, Optional, List
from app.prompts.extended_dual_channel_prompts import (
    get_prompt_for_operation,
    get_function_calling_schema,
    EXTENDED_DUAL_CHANNEL_PLAN_PROMPT,
    USER_PROFILE_UPDATE_PROMPT,
    DYNAMIC_BOOKING_PROMPT,
    AUXILIARY_MODULE_PROMPT,
    TRIP_METADATA_PROMPT
)
from app.utils.robust_json_parser import robust_json_parser
from app.utils.travel_dsl import travel_dsl
from app.services.langgraph_state_machine import travel_state_machine
from app.services.llm_service import LLMService
from app.models.extended_travel_plan import (
    ExtendedTravelPlan,
    UserProfile,
    DynamicBookings,
    AuxiliaryModules,
    TripMetadata,
    BookingDetails,
    FunctionCallingSchema
)

logger = logging.getLogger(__name__)


class ExtendedRobustLLMService:
    """扩展的稳健LLM服务，支持新的字段结构"""
    
    def __init__(self):
        self.llm_service = LLMService()
        self.json_parser = robust_json_parser
        self.dsl_parser = travel_dsl
        self.state_machine = travel_state_machine
        self.max_retries = 3
    
    async def process_extended_travel_request(
        self, 
        user_input: str, 
        context: Dict[str, Any] = None,
        operation_type: str = "create_plan"
    ) -> Dict[str, Any]:
        """
        处理扩展的旅行请求
        
        Args:
            user_input: 用户输入
            context: 上下文信息
            operation_type: 操作类型
            
        Returns:
            处理结果
        """
        try:
            # 选择合适的提示词
            prompt = get_prompt_for_operation(operation_type)
            
            # 调用LLM
            response = await self.llm_service.generate_response(
                prompt + f"\n\n用户请求：{user_input}",
                context=context
            )
            
            # 解析双通道响应
            natural_response, structured_data = self.json_parser.parse_dual_channel_response(response)
            
            # 验证和修复结构化数据
            validated_data = await self._validate_and_repair_extended_data(structured_data, operation_type)
            
            return {
                "natural_response": natural_response,
                "structured_data": validated_data,
                "operation_type": operation_type,
                "confidence": 0.9,
                "intent": self._extract_intent(user_input),
                "success": True
            }
            
        except Exception as e:
            logger.error(f"Error in extended robust LLM service: {e}")
            return self._create_error_response(str(e))
    
    async def _validate_and_repair_extended_data(
        self, 
        data: Dict[str, Any], 
        operation_type: str
    ) -> Dict[str, Any]:
        """
        验证和修复扩展数据结构
        
        Args:
            data: 结构化数据
            operation_type: 操作类型
            
        Returns:
            修复后的数据
        """
        try:
            if not data:
                return self._create_fallback_extended_data(operation_type)
            
            # 根据操作类型进行不同的验证
            if operation_type in ["create_plan", "update_plan"]:
                return await self._validate_travel_plan_data(data)
            elif operation_type == "update_user_profile":
                return await self._validate_user_profile_data(data)
            elif operation_type in ["add_booking", "update_booking_status"]:
                return await self._validate_booking_data(data)
            elif operation_type in ["add_weather_forecast", "update_packing_list", "add_map_pin"]:
                return await self._validate_auxiliary_data(data)
            elif operation_type in ["update_trip_metadata", "share_trip"]:
                return await self._validate_metadata_data(data)
            else:
                return data
                
        except Exception as e:
            logger.error(f"Error validating extended data: {e}")
            return self._create_fallback_extended_data(operation_type)
    
    async def _validate_travel_plan_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """验证旅行计划数据"""
        # 确保基本字段存在
        if "trip_info" not in data:
            data["trip_info"] = {
                "title": "旅行计划",
                "destination": "未知目的地",
                "duration": "待定",
                "travel_type": "family",
                "budget_level": "moderate",
                "overview": "详细信息请参考原始回复"
            }
        
        # 确保用户偏好字段存在
        if "user_profile" not in data:
            data["user_profile"] = {
                "budget_range": "待定",
                "accommodation_preferences": [],
                "dietary_restrictions": None,
                "travel_pace": "moderate",
                "transport_mode_preference": "直飞",
                "interests": [],
                "hobbies": [],
                "food_preferences": [],
                "accessibility_needs": [],
                "language_preference": "中文"
            }
        
        # 确保动态预订字段存在
        if "dynamic_bookings" not in data:
            data["dynamic_bookings"] = {
                "flights": [],
                "hotels": [],
                "car_rentals": [],
                "restaurant_bookings": [],
                "activity_reservations": [],
                "ticket_bookings": [],
                "other_bookings": []
            }
        
        # 确保辅助模块字段存在
        if "auxiliary_modules" not in data:
            data["auxiliary_modules"] = {
                "weather_forecast": [],
                "packing_list": {
                    "general_items": [],
                    "seasonal_items": [],
                    "activity_specific": [],
                    "documents": [],
                    "tips": []
                },
                "map_pins": [],
                "cultural_tips": {
                    "destination": "未知目的地",
                    "language_tips": [],
                    "etiquette": [],
                    "customs": [],
                    "dress_code": [],
                    "tipping": [],
                    "safety_tips": [],
                    "local_laws": []
                }
            }
        
        # 确保行程元信息字段存在
        if "trip_metadata" not in data:
            data["trip_metadata"] = {
                "booking_status": {
                    "flights": "pending",
                    "hotels": "pending",
                    "activities": "pending",
                    "transportation": "pending",
                    "overall_progress": 0.0
                },
                "shareable_link": None,
                "collaborators": [],
                "is_public": False,
                "version": 1,
                "archived": False,
                "last_modified_by": None,
                "total_bookings": 0,
                "completed_bookings": 0,
                "estimated_total_cost": "待定"
            }
        
        return data
    
    async def _validate_user_profile_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """验证用户偏好数据"""
        if "user_profile_updates" not in data:
            data["user_profile_updates"] = {}
        
        return data
    
    async def _validate_booking_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """验证预订数据"""
        if "booking_operation" not in data:
            data["booking_operation"] = {
                "action": "add",
                "booking_type": "other_booking",
                "booking_details": {},
                "status": "pending"
            }
        
        return data
    
    async def _validate_auxiliary_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """验证辅助模块数据"""
        if "auxiliary_updates" not in data:
            data["auxiliary_updates"] = {}
        
        return data
    
    async def _validate_metadata_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """验证元数据"""
        if "metadata_updates" not in data:
            data["metadata_updates"] = {}
        
        return data
    
    def _create_fallback_extended_data(self, operation_type: str) -> Dict[str, Any]:
        """创建fallback扩展数据"""
        fallback_data = {
            "trip_info": {
                "title": "旅行计划",
                "destination": "未知目的地",
                "duration": "待定",
                "travel_type": "family",
                "budget_level": "moderate",
                "overview": "详细信息请参考原始回复"
            },
            "user_profile": {
                "budget_range": "待定",
                "accommodation_preferences": [],
                "dietary_restrictions": None,
                "travel_pace": "moderate",
                "transport_mode_preference": "直飞",
                "interests": [],
                "hobbies": [],
                "food_preferences": [],
                "accessibility_needs": [],
                "language_preference": "中文"
            },
            "dynamic_bookings": {
                "flights": [],
                "hotels": [],
                "car_rentals": [],
                "restaurant_bookings": [],
                "activity_reservations": [],
                "ticket_bookings": [],
                "other_bookings": []
            },
            "auxiliary_modules": {
                "weather_forecast": [],
                "packing_list": {
                    "general_items": [],
                    "seasonal_items": [],
                    "activity_specific": [],
                    "documents": [],
                    "tips": []
                },
                "map_pins": [],
                "cultural_tips": {
                    "destination": "未知目的地",
                    "language_tips": [],
                    "etiquette": [],
                    "customs": [],
                    "dress_code": [],
                    "tipping": [],
                    "safety_tips": [],
                    "local_laws": []
                }
            },
            "trip_metadata": {
                "booking_status": {
                    "flights": "pending",
                    "hotels": "pending",
                    "activities": "pending",
                    "transportation": "pending",
                    "overall_progress": 0.0
                },
                "shareable_link": None,
                "collaborators": [],
                "is_public": False,
                "version": 1,
                "archived": False,
                "last_modified_by": None,
                "total_bookings": 0,
                "completed_bookings": 0,
                "estimated_total_cost": "待定"
            }
        }
        
        # 根据操作类型调整fallback数据
        if operation_type == "update_user_profile":
            return {"user_profile_updates": {}}
        elif operation_type in ["add_booking", "update_booking_status"]:
            return {"booking_operation": {"action": "add", "booking_type": "other_booking", "booking_details": {}, "status": "pending"}}
        elif operation_type in ["add_weather_forecast", "update_packing_list", "add_map_pin"]:
            return {"auxiliary_updates": {}}
        elif operation_type in ["update_trip_metadata", "share_trip"]:
            return {"metadata_updates": {}}
        
        return fallback_data
    
    def _extract_intent(self, user_input: str) -> str:
        """提取用户意图"""
        user_input_lower = user_input.lower()
        
        if any(keyword in user_input_lower for keyword in ["偏好", "喜欢", "preference", "like"]):
            return "update_user_profile"
        elif any(keyword in user_input_lower for keyword in ["预订", "book", "reserve"]):
            return "add_booking"
        elif any(keyword in user_input_lower for keyword in ["天气", "weather"]):
            return "add_weather_forecast"
        elif any(keyword in user_input_lower for keyword in ["打包", "packing", "行李"]):
            return "update_packing_list"
        elif any(keyword in user_input_lower for keyword in ["地图", "map", "位置"]):
            return "add_map_pin"
        elif any(keyword in user_input_lower for keyword in ["分享", "share", "协作"]):
            return "share_trip"
        elif any(keyword in user_input_lower for keyword in ["航班", "flight", "机票"]):
            return "flight"
        elif any(keyword in user_input_lower for keyword in ["行程", "itinerary", "计划"]):
            return "itinerary"
        elif any(keyword in user_input_lower for keyword in ["去", "到", "visit", "travel"]):
            return "travel_planning"
        else:
            return "general"
    
    def _create_error_response(self, error_message: str) -> Dict[str, Any]:
        """创建错误响应"""
        return {
            "natural_response": "抱歉，处理您的请求时遇到了问题。请重新描述您的需求，我会尽力为您提供帮助。",
            "structured_data": {},
            "operation_type": "error",
            "confidence": 0.0,
            "intent": "error",
            "success": False,
            "error": error_message
        }
    
    def get_function_calling_schema(self) -> Dict[str, Any]:
        """获取Function Calling参数模式"""
        return get_function_calling_schema()
    
    async def process_with_function_calling(
        self, 
        user_input: str, 
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        使用Function Calling处理请求
        
        Args:
            user_input: 用户输入
            context: 上下文信息
            
        Returns:
            处理结果
        """
        try:
            # 这里可以集成OpenAI的Function Calling功能
            # 暂时使用传统方式处理
            return await self.process_extended_travel_request(
                user_input, 
                context, 
                operation_type="create_plan"
            )
            
        except Exception as e:
            logger.error(f"Error in function calling processing: {e}")
            return self._create_error_response(str(e))


# 全局实例
extended_robust_llm_service = ExtendedRobustLLMService()



