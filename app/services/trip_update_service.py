"""
Trip Update Service for Phase 3 - Dynamic trip updates and confirmations
"""
import logging
import uuid
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from app.models.enhanced_travel_plan import EnhancedTravelPlan, TripUpdate, TripItem, TripDay
from app.services.database import database_service
from app.services.llm_service import LLMService

logger = logging.getLogger(__name__)


class TripUpdateService:
    """Service for handling dynamic trip updates and user confirmations"""
    
    def __init__(self):
        self.llm_service = LLMService()
        self.pending_updates: Dict[str, Dict] = {}  # chat_id -> pending update data
    
    async def generate_trip_update(
        self, 
        chat_id: int, 
        user_message: str, 
        current_trip: Optional[EnhancedTravelPlan] = None
    ) -> Tuple[bool, str, Optional[Dict]]:
        """
        Generate a trip update based on user message
        Returns: (has_conflicts, update_message, update_data)
        """
        try:
            if not current_trip:
                # No existing trip, create new one
                return await self._create_new_trip(chat_id, user_message)
            
            # Analyze user request for updates
            update_analysis = await self._analyze_update_request(user_message, current_trip)
            
            if update_analysis.get('has_conflicts', False):
                # Has conflicts, need user confirmation
                conflict_message = self._format_conflict_message(update_analysis)
                self.pending_updates[str(chat_id)] = update_analysis
                return True, conflict_message, update_analysis
            
            # No conflicts, can apply update directly
            return False, "更新已應用", update_analysis
            
        except Exception as e:
            logger.error(f"Error generating trip update: {e}")
            return False, f"更新失敗: {str(e)}", None
    
    async def confirm_update(
        self, 
        chat_id: int, 
        confirmation: bool, 
        user_name: str = "User"
    ) -> Tuple[bool, str, Optional[str]]:
        """
        Confirm or reject a pending update
        Returns: (success, message, trip_id)
        """
        try:
            chat_key = str(chat_id)
            if chat_key not in self.pending_updates:
                return False, "沒有待確認的更新", None
            
            update_data = self.pending_updates[chat_key]
            
            if not confirmation:
                # User rejected the update
                del self.pending_updates[chat_key]
                return True, "更新已取消", None
            
            # Apply the confirmed update
            trip_id = await self._apply_update(update_data, user_name)
            del self.pending_updates[chat_key]
            
            return True, "更新已確認並應用", trip_id
            
        except Exception as e:
            logger.error(f"Error confirming update: {e}")
            return False, f"確認更新失敗: {str(e)}", None
    
    async def _create_new_trip(self, chat_id: int, user_message: str) -> Tuple[bool, str, Optional[Dict]]:
        """Create a new trip based on user message"""
        try:
            # Use existing LLM service to generate trip
            context = {
                "chat_id": chat_id,
                "chat_type": "private",  # Default to private
                "user_name": "User"
            }
            
            travel_plan = await self.llm_service.generate_structured_travel_plan(context, user_message)
            
            # Convert to EnhancedTravelPlan format
            enhanced_plan = await self._convert_to_enhanced_plan(travel_plan, chat_id)
            
            # Save to database
            trip_id = await database_service.save_trip(enhanced_plan)
            
            return False, f"新行程已創建！", {"trip_id": trip_id, "action": "create"}
            
        except Exception as e:
            logger.error(f"Error creating new trip: {e}")
            return False, f"創建行程失敗: {str(e)}", None
    
    async def _analyze_update_request(self, user_message: str, current_trip: EnhancedTravelPlan) -> Dict:
        """Analyze user request for potential conflicts"""
        try:
            # Use LLM to analyze the update request
            analysis_prompt = f"""
            分析用戶的行程更新請求，檢查是否有時間衝突或其他問題。
            
            當前行程: {getattr(current_trip, 'trip_name', getattr(current_trip, 'title', '未知行程'))}
            用戶請求: {user_message}
            
            請分析：
            1. 是否有時間衝突（如重複預訂酒店、航班衝突等）
            2. 建議的更新內容
            3. 是否需要用戶確認
            
            返回JSON格式：
            {{
                "has_conflicts": true/false,
                "conflict_details": "衝突詳情",
                "suggested_updates": {{}},
                "requires_confirmation": true/false,
                "update_type": "add_item/remove_item/modify_item/change_schedule"
            }}
            """
            
            response = await self.llm_service.client.chat.completions.create(
                model=self.llm_service.model,
                messages=[
                    {"role": "system", "content": "你是一個專業的行程規劃助手，負責分析行程更新請求。"},
                    {"role": "user", "content": analysis_prompt}
                ],
                max_tokens=1000,
                temperature=0.3,
                response_format={"type": "json_object"}
            )
            
            analysis = response.choices[0].message.content
            return eval(analysis)  # Parse JSON response
            
        except Exception as e:
            logger.error(f"Error analyzing update request: {e}")
            return {
                "has_conflicts": False,
                "conflict_details": "",
                "suggested_updates": {},
                "requires_confirmation": False,
                "update_type": "unknown"
            }
    
    def _format_conflict_message(self, update_analysis: Dict) -> str:
        """Format conflict message for user"""
        conflict_details = update_analysis.get('conflict_details', '')
        update_type = update_analysis.get('update_type', 'unknown')
        
        message = "⚠️ 檢測到潛在衝突：\n\n"
        message += f"{conflict_details}\n\n"
        message += "請確認是否要繼續此更新？\n"
        message += "回覆 '確認' 繼續，或 '取消' 停止更新。"
        
        return message
    
    async def _apply_update(self, update_data: Dict, user_name: str) -> str:
        """Apply the confirmed update to the trip"""
        try:
            # This is a placeholder - in real implementation, you would:
            # 1. Get the current trip from database
            # 2. Apply the updates
            # 3. Save the updated trip
            # 4. Log the update
            
            trip_id = update_data.get('trip_id', 'unknown')
            logger.info(f"Applied update to trip {trip_id} by {user_name}")
            
            return trip_id
            
        except Exception as e:
            logger.error(f"Error applying update: {e}")
            raise
    
    async def _convert_to_enhanced_plan(self, travel_plan, chat_id: int) -> EnhancedTravelPlan:
        """Convert TravelPlan to EnhancedTravelPlan format"""
        # This is a simplified conversion - you would need to implement
        # the full conversion logic based on your data models
        
        from app.models.enhanced_travel_plan import (
            EnhancedTravelPlan, TripDay, TripItem, ItemType,
            DepartureInfo, OverviewMap, CategoryViews, UserPreference
        )
        
        # Create basic enhanced plan structure
        enhanced_plan = EnhancedTravelPlan(
            trip_id=str(uuid.uuid4())[:8],
            user_id=f"user_{chat_id}",
            chat_id=chat_id,
            trip_name=travel_plan.title,
            budget_per_person="待定",
            departure_info=DepartureInfo(
                departure_city="待定",
                departure_airport="待定",
                arrival_airport="待定",
                date="待定"
            ),
            overview_map=OverviewMap(
                route=["待定"],
                coordinates={}
            ),
            category_views=CategoryViews(
                transportation={},
                accommodations={},
                visa_requirements={}
            ),
            days=[],
            user_preferences=UserPreference(
                user_id=f"user_{chat_id}",
                preferences={},
                custom_tags=[]
            ),
            status="active",
            version=1
        )
        
        return enhanced_plan
    
    def get_trip_web_url(self, trip_id: str) -> str:
        """Generate web URL for trip"""
        return f"http://localhost:8000/trip/{trip_id}"
    
    def clear_pending_update(self, chat_id: int) -> bool:
        """Clear pending update for a chat"""
        chat_key = str(chat_id)
        if chat_key in self.pending_updates:
            del self.pending_updates[chat_key]
            return True
        return False


# Global service instance
trip_update_service = TripUpdateService()
