"""
User Preference Service for managing individual user preferences by Telegram User ID
"""
import logging
from typing import Dict, Optional, List, Any
from datetime import datetime
from app.models.enhanced_travel_plan import UserPreference

logger = logging.getLogger(__name__)


class UserPreferenceService:
    """Service for managing user preferences by Telegram User ID"""
    
    def __init__(self):
        # In production, this should be replaced with database storage
        self.preferences_storage: Dict[str, UserPreference] = {}
    
    def get_user_preferences(self, telegram_user_id: str) -> Optional[UserPreference]:
        """Get user preferences by Telegram User ID"""
        return self.preferences_storage.get(telegram_user_id)
    
    def update_user_preferences(
        self, 
        telegram_user_id: str,
        preferences: Dict[str, Any],
        telegram_username: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None
    ) -> UserPreference:
        """Update user preferences by Telegram User ID"""
        
        # Get existing preferences or create new
        existing_prefs = self.preferences_storage.get(telegram_user_id)
        
        if existing_prefs:
            # Update existing preferences
            existing_prefs.preferences.update(preferences)
            existing_prefs.updated_at = datetime.now()
            if telegram_username:
                existing_prefs.telegram_username = telegram_username
            if first_name:
                existing_prefs.first_name = first_name
            if last_name:
                existing_prefs.last_name = last_name
            
            user_prefs = existing_prefs
        else:
            # Create new preferences
            user_prefs = UserPreference(
                user_id=telegram_user_id,
                telegram_username=telegram_username,
                first_name=first_name,
                last_name=last_name,
                preferences=preferences,
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
        
        # Store preferences
        self.preferences_storage[telegram_user_id] = user_prefs
        
        logger.info(f"Updated preferences for Telegram user {telegram_user_id}")
        return user_prefs
    
    def add_custom_tag(self, telegram_user_id: str, tag: str) -> bool:
        """Add a custom tag to user preferences"""
        user_prefs = self.get_user_preferences(telegram_user_id)
        if user_prefs:
            if tag not in user_prefs.custom_tags:
                user_prefs.custom_tags.append(tag)
                user_prefs.updated_at = datetime.now()
                return True
        return False
    
    def remove_custom_tag(self, telegram_user_id: str, tag: str) -> bool:
        """Remove a custom tag from user preferences"""
        user_prefs = self.get_user_preferences(telegram_user_id)
        if user_prefs:
            if tag in user_prefs.custom_tags:
                user_prefs.custom_tags.remove(tag)
                user_prefs.updated_at = datetime.now()
                return True
        return False
    
    def get_preference_value(self, telegram_user_id: str, category: str) -> Any:
        """Get a specific preference value for a user"""
        user_prefs = self.get_user_preferences(telegram_user_id)
        if user_prefs:
            return user_prefs.preferences.get(category)
        return None
    
    def set_preference_value(self, telegram_user_id: str, category: str, value: Any) -> bool:
        """Set a specific preference value for a user"""
        user_prefs = self.get_user_preferences(telegram_user_id)
        if user_prefs:
            user_prefs.preferences[category] = value
            user_prefs.updated_at = datetime.now()
            return True
        return False
    
    def get_all_users(self) -> List[UserPreference]:
        """Get all user preferences (for admin purposes)"""
        return list(self.preferences_storage.values())
    
    def delete_user_preferences(self, telegram_user_id: str) -> bool:
        """Delete user preferences"""
        if telegram_user_id in self.preferences_storage:
            del self.preferences_storage[telegram_user_id]
            logger.info(f"Deleted preferences for Telegram user {telegram_user_id}")
            return True
        return False
    
    def get_preference_statistics(self) -> Dict[str, Any]:
        """Get statistics about user preferences"""
        total_users = len(self.preferences_storage)
        
        # Count preferences by category
        category_counts = {}
        for user_prefs in self.preferences_storage.values():
            for category in user_prefs.preferences.keys():
                category_counts[category] = category_counts.get(category, 0) + 1
        
        # Count custom tags
        tag_counts = {}
        for user_prefs in self.preferences_storage.values():
            for tag in user_prefs.custom_tags:
                tag_counts[tag] = tag_counts.get(tag, 0) + 1
        
        return {
            "total_users": total_users,
            "category_counts": category_counts,
            "popular_tags": sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:10]
        }


# Global user preference service instance
user_preference_service = UserPreferenceService()
