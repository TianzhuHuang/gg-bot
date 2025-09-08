import json
import os
from typing import Dict, List, Optional
from datetime import datetime
from app.models.travel_plan import TravelPlan

class FileStorage:
    """File-based storage for travel plans with active trip management"""
    
    def __init__(self, storage_file: str = "trip_storage.json"):
        self.storage_file = storage_file
        self.plans: Dict[str, TravelPlan] = {}
        self.active_plans: Dict[int, str] = {}  # chat_id -> active_plan_id
        self._load_from_file()
    
    def _load_from_file(self):
        """Load plans from file"""
        if os.path.exists(self.storage_file):
            try:
                with open(self.storage_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    
                    # Load plans
                    for plan_id, plan_data in data.items():
                        if plan_id.startswith('_active_'):
                            # Skip active plan markers
                            continue
                        # Convert dict back to TravelPlan object
                        self.plans[plan_id] = TravelPlan(**plan_data)
                    
                    # Load active plan mappings
                    for key, value in data.items():
                        if key.startswith('_active_'):
                            chat_id = int(key.replace('_active_', ''))
                            self.active_plans[chat_id] = value
                            
            except Exception as e:
                print(f"Error loading from file: {e}")
    
    def _save_to_file(self):
        """Save plans to file"""
        try:
            data = {}
            # Save plans
            for plan_id, plan in self.plans.items():
                data[plan_id] = plan.dict()
            
            # Save active plan mappings
            for chat_id, plan_id in self.active_plans.items():
                data[f'_active_{chat_id}'] = plan_id
            
            with open(self.storage_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2, default=str)
        except Exception as e:
            print(f"Error saving to file: {e}")
    
    def save_plan(self, plan: TravelPlan) -> str:
        """Save a travel plan"""
        self.plans[plan.id] = plan
        self._save_to_file()
        return plan.id
    
    def get_plan(self, plan_id: str) -> Optional[TravelPlan]:
        """Get a travel plan by ID"""
        return self.plans.get(plan_id)
    
    def get_plan_by_chat_id(self, chat_id: int) -> Optional[TravelPlan]:
        """Get the most recent plan for a specific chat"""
        chat_plans = [plan for plan in self.plans.values() if plan.chat_id == chat_id]
        if not chat_plans:
            return None
        
        # Return the most recent plan (by creation time)
        return max(chat_plans, key=lambda p: p.created_at)
    
    def get_chat_plans(self, chat_id: int) -> List[TravelPlan]:
        """Get all plans for a specific chat"""
        return [plan for plan in self.plans.values() if plan.chat_id == chat_id]
    
    def get_active_plan(self, chat_id: int) -> Optional[TravelPlan]:
        """Get the active plan for a specific chat"""
        active_plan_id = self.active_plans.get(chat_id)
        if active_plan_id:
            return self.plans.get(active_plan_id)
        return None
    
    def set_active_plan(self, chat_id: int, plan_id: str) -> bool:
        """Set the active plan for a specific chat"""
        try:
            if plan_id in self.plans and self.plans[plan_id].chat_id == chat_id:
                self.active_plans[chat_id] = plan_id
                self._save_to_file()
                return True
            return False
        except Exception as e:
            print(f"Error setting active plan: {e}")
            return False
    
    def reload_from_file(self):
        """Reload plans from file (useful for web server)"""
        self._load_from_file()

# Global file storage instance
file_storage = FileStorage()






