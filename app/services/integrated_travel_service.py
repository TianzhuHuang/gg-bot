"""
集成旅行服务 - 整合扩展架构到现有系统
将新的字段结构、用户偏好、动态预订等功能整合到现有的消息处理流程中
"""
import logging
import time
from typing import Dict, Any, Optional, List
from app.services.extended_robust_llm_service import extended_robust_llm_service
from app.services.file_storage import file_storage
from app.models.travel_plan import TravelPlan
from app.models.extended_travel_plan import (
    ExtendedTravelPlan,
    UserProfile,
    DynamicBookings,
    AuxiliaryModules,
    TripMetadata,
    BookingDetails
)
from app.utils.robust_json_parser import robust_json_parser

logger = logging.getLogger(__name__)


class IntegratedTravelService:
    """集成旅行服务，整合扩展架构"""
    
    def __init__(self):
        self.extended_service = extended_robust_llm_service
        self.storage = file_storage
        self.json_parser = robust_json_parser
    
    async def process_user_message(
        self, 
        user_input: str, 
        chat_id: int,
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        处理用户消息，整合扩展架构
        
        Args:
            user_input: 用户输入
            chat_id: 聊天ID
            context: 上下文信息
            
        Returns:
            处理结果
        """
        try:
            # 分析用户意图
            intent = self._analyze_user_intent(user_input)
            
            # 根据意图选择处理方式
            if intent == "create_plan":
                return await self._handle_create_plan(user_input, chat_id, context)
            elif intent == "update_user_profile":
                return await self._handle_update_user_profile(user_input, chat_id, context)
            elif intent == "add_booking":
                return await self._handle_add_booking(user_input, chat_id, context)
            elif intent == "add_weather_forecast":
                return await self._handle_add_weather_forecast(user_input, chat_id, context)
            elif intent == "update_packing_list":
                return await self._handle_update_packing_list(user_input, chat_id, context)
            elif intent == "add_map_pin":
                return await self._handle_add_map_pin(user_input, chat_id, context)
            elif intent == "share_trip":
                return await self._handle_share_trip(user_input, chat_id, context)
            else:
                return await self._handle_general_request(user_input, chat_id, context)
                
        except Exception as e:
            logger.error(f"Error in integrated travel service: {e}")
            return self._create_error_response(str(e))
    
    def _analyze_user_intent(self, user_input: str) -> str:
        """分析用户意图"""
        user_input_lower = user_input.lower()
        
        # 用户偏好相关
        if any(keyword in user_input_lower for keyword in ["偏好", "喜欢", "preference", "like", "习惯"]):
            return "update_user_profile"
        
        # 预订相关
        elif any(keyword in user_input_lower for keyword in ["预订", "book", "reserve", "订", "买票"]):
            return "add_booking"
        
        # 天气相关
        elif any(keyword in user_input_lower for keyword in ["天气", "weather", "温度", "下雨"]):
            return "add_weather_forecast"
        
        # 打包相关
        elif any(keyword in user_input_lower for keyword in ["打包", "packing", "行李", "带什么", "准备"]):
            return "update_packing_list"
        
        # 地图相关
        elif any(keyword in user_input_lower for keyword in ["地图", "map", "位置", "坐标", "导航"]):
            return "add_map_pin"
        
        # 分享相关
        elif any(keyword in user_input_lower for keyword in ["分享", "share", "协作", "邀请", "一起"]):
            return "share_trip"
        
        # 创建行程相关
        elif any(keyword in user_input_lower for keyword in ["规划", "计划", "行程", "去", "到", "旅行"]):
            return "create_plan"
        
        else:
            return "general"
    
    async def _handle_create_plan(
        self, 
        user_input: str, 
        chat_id: int, 
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """处理创建行程请求"""
        try:
            # 使用扩展服务处理
            result = await self.extended_service.process_extended_travel_request(
                user_input,
                context=context,
                operation_type="create_plan"
            )
            
            if result.get("success", False):
                # 将扩展数据转换为传统格式
                traditional_plan = await self._convert_extended_to_traditional(
                    result["structured_data"], 
                    chat_id
                )
                
                # 保存到存储
                plan_id = await self.storage.save_plan(traditional_plan)
                
                return {
                    "success": True,
                    "message": result["natural_response"],
                    "plan_id": plan_id,
                    "data": traditional_plan
                }
            else:
                return result
                
        except Exception as e:
            logger.error(f"Error handling create plan: {e}")
            return self._create_error_response(str(e))
    
    async def _handle_update_user_profile(
        self, 
        user_input: str, 
        chat_id: int, 
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """处理更新用户偏好请求"""
        try:
            # 使用扩展服务处理
            result = await self.extended_service.process_extended_travel_request(
                user_input,
                context=context,
                operation_type="update_user_profile"
            )
            
            if result.get("success", False):
                # 获取当前活跃行程
                active_plan_id = self.storage.get_active_plan(chat_id)
                if active_plan_id:
                    # 更新行程中的用户偏好
                    await self._update_plan_user_profile(active_plan_id, result["structured_data"])
                
                return {
                    "success": True,
                    "message": result["natural_response"],
                    "updated_fields": ["user_profile"]
                }
            else:
                return result
                
        except Exception as e:
            logger.error(f"Error handling update user profile: {e}")
            return self._create_error_response(str(e))
    
    async def _handle_add_booking(
        self, 
        user_input: str, 
        chat_id: int, 
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """处理添加预订请求"""
        try:
            # 使用扩展服务处理
            result = await self.extended_service.process_extended_travel_request(
                user_input,
                context=context,
                operation_type="add_booking"
            )
            
            if result.get("success", False):
                # 获取当前活跃行程
                active_plan_id = self.storage.get_active_plan(chat_id)
                if active_plan_id:
                    # 添加预订到行程
                    await self._add_booking_to_plan(active_plan_id, result["structured_data"])
                
                return {
                    "success": True,
                    "message": result["natural_response"],
                    "updated_fields": ["dynamic_bookings"]
                }
            else:
                return result
                
        except Exception as e:
            logger.error(f"Error handling add booking: {e}")
            return self._create_error_response(str(e))
    
    async def _handle_add_weather_forecast(
        self, 
        user_input: str, 
        chat_id: int, 
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """处理添加天气预报请求"""
        try:
            # 使用扩展服务处理
            result = await self.extended_service.process_extended_travel_request(
                user_input,
                context=context,
                operation_type="add_weather_forecast"
            )
            
            if result.get("success", False):
                # 获取当前活跃行程
                active_plan_id = self.storage.get_active_plan(chat_id)
                if active_plan_id:
                    # 添加天气预报到行程
                    await self._add_weather_to_plan(active_plan_id, result["structured_data"])
                
                return {
                    "success": True,
                    "message": result["natural_response"],
                    "updated_fields": ["auxiliary_modules"]
                }
            else:
                return result
                
        except Exception as e:
            logger.error(f"Error handling add weather forecast: {e}")
            return self._create_error_response(str(e))
    
    async def _handle_update_packing_list(
        self, 
        user_input: str, 
        chat_id: int, 
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """处理更新打包清单请求"""
        try:
            # 使用扩展服务处理
            result = await self.extended_service.process_extended_travel_request(
                user_input,
                context=context,
                operation_type="update_packing_list"
            )
            
            if result.get("success", False):
                # 获取当前活跃行程
                active_plan_id = self.storage.get_active_plan(chat_id)
                if active_plan_id:
                    # 更新打包清单
                    await self._update_packing_list_in_plan(active_plan_id, result["structured_data"])
                
                return {
                    "success": True,
                    "message": result["natural_response"],
                    "updated_fields": ["auxiliary_modules"]
                }
            else:
                return result
                
        except Exception as e:
            logger.error(f"Error handling update packing list: {e}")
            return self._create_error_response(str(e))
    
    async def _handle_add_map_pin(
        self, 
        user_input: str, 
        chat_id: int, 
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """处理添加地图标注请求"""
        try:
            # 使用扩展服务处理
            result = await self.extended_service.process_extended_travel_request(
                user_input,
                context=context,
                operation_type="add_map_pin"
            )
            
            if result.get("success", False):
                # 获取当前活跃行程
                active_plan_id = self.storage.get_active_plan(chat_id)
                if active_plan_id:
                    # 添加地图标注
                    await self._add_map_pin_to_plan(active_plan_id, result["structured_data"])
                
                return {
                    "success": True,
                    "message": result["natural_response"],
                    "updated_fields": ["auxiliary_modules"]
                }
            else:
                return result
                
        except Exception as e:
            logger.error(f"Error handling add map pin: {e}")
            return self._create_error_response(str(e))
    
    async def _handle_share_trip(
        self, 
        user_input: str, 
        chat_id: int, 
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """处理分享行程请求"""
        try:
            # 使用扩展服务处理
            result = await self.extended_service.process_extended_travel_request(
                user_input,
                context=context,
                operation_type="share_trip"
            )
            
            if result.get("success", False):
                # 获取当前活跃行程
                active_plan_id = self.storage.get_active_plan(chat_id)
                if active_plan_id:
                    # 更新分享设置
                    await self._update_trip_sharing(active_plan_id, result["structured_data"])
                
                return {
                    "success": True,
                    "message": result["natural_response"],
                    "updated_fields": ["trip_metadata"]
                }
            else:
                return result
                
        except Exception as e:
            logger.error(f"Error handling share trip: {e}")
            return self._create_error_response(str(e))
    
    async def _handle_general_request(
        self, 
        user_input: str, 
        chat_id: int, 
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """处理一般请求"""
        try:
            # 使用扩展服务处理
            result = await self.extended_service.process_extended_travel_request(
                user_input,
                context=context,
                operation_type="create_plan"
            )
            
            return {
                "success": result.get("success", False),
                "message": result.get("natural_response", "处理完成"),
                "data": result.get("structured_data", {})
            }
            
        except Exception as e:
            logger.error(f"Error handling general request: {e}")
            return self._create_error_response(str(e))
    
    async def _convert_extended_to_traditional(
        self, 
        extended_data: Dict[str, Any], 
        chat_id: int
    ) -> TravelPlan:
        """将扩展数据转换为传统格式"""
        try:
            trip_info = extended_data.get("trip_info", {})
            user_profile = extended_data.get("user_profile", {})
            dynamic_bookings = extended_data.get("dynamic_bookings", {})
            auxiliary_modules = extended_data.get("auxiliary_modules", {})
            trip_metadata = extended_data.get("trip_metadata", {})
            
            # 创建传统格式的行程计划
            traditional_plan = TravelPlan(
                id=f"trip_{chat_id}_{int(time.time())}",
                title=trip_info.get("title", "旅行计划"),
                destination=trip_info.get("destination", "未知目的地"),
                duration=trip_info.get("duration", "待定"),
                travel_type=trip_info.get("travel_type", "family"),
                budget_level=trip_info.get("budget_level", "moderate"),
                overview=trip_info.get("overview", "详细信息请参考原始回复"),
                itinerary=extended_data.get("itinerary", []),
                accommodations=extended_data.get("accommodations", []),
                total_budget_estimate=user_profile.get("budget_range", "待定"),
                packing_list=auxiliary_modules.get("packing_list", {}).get("general_items", []),
                local_tips=auxiliary_modules.get("cultural_tips", {}).get("safety_tips", []),
                created_by=str(chat_id),
                chat_id=chat_id,
                # 新增扩展字段
                user_profile=user_profile,
                dynamic_bookings=dynamic_bookings,
                auxiliary_modules=auxiliary_modules,
                trip_metadata=trip_metadata
            )
            
            return traditional_plan
            
        except Exception as e:
            logger.error(f"Error converting extended to traditional: {e}")
            raise
    
    async def _update_plan_user_profile(self, plan_id: str, profile_data: Dict[str, Any]):
        """更新行程中的用户偏好"""
        try:
            plan = await self.storage.get_plan(plan_id)
            if plan:
                plan.user_profile = profile_data.get("user_profile_updates", {})
                await self.storage.save_plan(plan)
                
        except Exception as e:
            logger.error(f"Error updating plan user profile: {e}")
    
    async def _add_booking_to_plan(self, plan_id: str, booking_data: Dict[str, Any]):
        """添加预订到行程"""
        try:
            plan = await self.storage.get_plan(plan_id)
            if plan:
                if not plan.dynamic_bookings:
                    plan.dynamic_bookings = {}
                
                booking_operation = booking_data.get("booking_operation", {})
                booking_type = booking_operation.get("booking_type", "other_booking")
                booking_details = booking_operation.get("booking_details", {})
                
                if booking_type not in plan.dynamic_bookings:
                    plan.dynamic_bookings[booking_type] = []
                
                plan.dynamic_bookings[booking_type].append(booking_details)
                await self.storage.save_plan(plan)
                
        except Exception as e:
            logger.error(f"Error adding booking to plan: {e}")
    
    async def _add_weather_to_plan(self, plan_id: str, weather_data: Dict[str, Any]):
        """添加天气预报到行程"""
        try:
            plan = await self.storage.get_plan(plan_id)
            if plan:
                if not plan.auxiliary_modules:
                    plan.auxiliary_modules = {}
                
                auxiliary_updates = weather_data.get("auxiliary_updates", {})
                weather_forecast = auxiliary_updates.get("weather_forecast", [])
                
                if "weather_forecast" not in plan.auxiliary_modules:
                    plan.auxiliary_modules["weather_forecast"] = []
                
                plan.auxiliary_modules["weather_forecast"].extend(weather_forecast)
                await self.storage.save_plan(plan)
                
        except Exception as e:
            logger.error(f"Error adding weather to plan: {e}")
    
    async def _update_packing_list_in_plan(self, plan_id: str, packing_data: Dict[str, Any]):
        """更新行程中的打包清单"""
        try:
            plan = await self.storage.get_plan(plan_id)
            if plan:
                if not plan.auxiliary_modules:
                    plan.auxiliary_modules = {}
                
                auxiliary_updates = packing_data.get("auxiliary_updates", {})
                packing_list = auxiliary_updates.get("packing_list", {})
                
                plan.auxiliary_modules["packing_list"] = packing_list
                await self.storage.save_plan(plan)
                
        except Exception as e:
            logger.error(f"Error updating packing list in plan: {e}")
    
    async def _add_map_pin_to_plan(self, plan_id: str, map_data: Dict[str, Any]):
        """添加地图标注到行程"""
        try:
            plan = await self.storage.get_plan(plan_id)
            if plan:
                if not plan.auxiliary_modules:
                    plan.auxiliary_modules = {}
                
                auxiliary_updates = map_data.get("auxiliary_updates", {})
                map_pins = auxiliary_updates.get("map_pins", [])
                
                if "map_pins" not in plan.auxiliary_modules:
                    plan.auxiliary_modules["map_pins"] = []
                
                plan.auxiliary_modules["map_pins"].extend(map_pins)
                await self.storage.save_plan(plan)
                
        except Exception as e:
            logger.error(f"Error adding map pin to plan: {e}")
    
    async def _update_trip_sharing(self, plan_id: str, sharing_data: Dict[str, Any]):
        """更新行程分享设置"""
        try:
            plan = await self.storage.get_plan(plan_id)
            if plan:
                if not plan.trip_metadata:
                    plan.trip_metadata = {}
                
                metadata_updates = sharing_data.get("metadata_updates", {})
                plan.trip_metadata.update(metadata_updates)
                await self.storage.save_plan(plan)
                
        except Exception as e:
            logger.error(f"Error updating trip sharing: {e}")
    
    def _create_error_response(self, error_message: str) -> Dict[str, Any]:
        """创建错误响应"""
        return {
            "success": False,
            "message": "抱歉，处理您的请求时遇到了问题。请重新描述您的需求，我会尽力为您提供帮助。",
            "error": error_message
        }


# 全局实例
integrated_travel_service = IntegratedTravelService()
