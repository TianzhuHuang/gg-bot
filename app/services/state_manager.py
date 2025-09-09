import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
import json
import uuid

logger = logging.getLogger(__name__)


@dataclass
class PlanState:
    """计划状态"""
    plan_id: str
    plan_data: Dict[str, Any]
    last_modified: datetime
    version: int
    chat_id: int
    is_active: bool = True


class StateManager:
    """状态管理器 - 显式存储和管理行程状态"""
    
    def __init__(self):
        self.active_plans: Dict[str, PlanState] = {}  # plan_id -> PlanState
        self.chat_plans: Dict[int, List[str]] = {}    # chat_id -> [plan_ids]
        self.plan_versions: Dict[str, List[PlanState]] = {}  # plan_id -> [versions]
    
    def create_plan_state(self, plan_data: Dict[str, Any], chat_id: int) -> str:
        """创建新的计划状态"""
        plan_id = plan_data.get("id", str(uuid.uuid4()))
        
        state = PlanState(
            plan_id=plan_id,
            plan_data=plan_data,
            last_modified=datetime.now(),
            version=1,
            chat_id=chat_id
        )
        
        self.active_plans[plan_id] = state
        self.plan_versions[plan_id] = [state]
        
        if chat_id not in self.chat_plans:
            self.chat_plans[chat_id] = []
        self.chat_plans[chat_id].append(plan_id)
        
        logger.info(f"Created plan state: {plan_id} for chat {chat_id}")
        return plan_id
    
    def get_plan_state(self, plan_id: str) -> Optional[PlanState]:
        """获取计划状态"""
        return self.active_plans.get(plan_id)
    
    def get_chat_active_plan(self, chat_id: int) -> Optional[PlanState]:
        """获取聊天的活跃计划"""
        if chat_id not in self.chat_plans:
            return None
        
        # 返回最新的活跃计划
        for plan_id in reversed(self.chat_plans[chat_id]):
            state = self.active_plans.get(plan_id)
            if state and state.is_active:
                return state
        
        return None
    
    def update_plan_state(self, plan_id: str, updated_data: Dict[str, Any]) -> bool:
        """更新计划状态"""
        if plan_id not in self.active_plans:
            logger.error(f"Plan {plan_id} not found")
            return False
        
        current_state = self.active_plans[plan_id]
        
        # 创建新版本
        new_state = PlanState(
            plan_id=plan_id,
            plan_data=updated_data,
            last_modified=datetime.now(),
            version=current_state.version + 1,
            chat_id=current_state.chat_id,
            is_active=True
        )
        
        # 更新状态
        self.active_plans[plan_id] = new_state
        self.plan_versions[plan_id].append(new_state)
        
        # 保持版本历史不超过10个
        if len(self.plan_versions[plan_id]) > 10:
            self.plan_versions[plan_id] = self.plan_versions[plan_id][-10:]
        
        logger.info(f"Updated plan state: {plan_id} to version {new_state.version}")
        return True
    
    def deactivate_plan(self, plan_id: str) -> bool:
        """停用计划"""
        if plan_id not in self.active_plans:
            return False
        
        self.active_plans[plan_id].is_active = False
        logger.info(f"Deactivated plan: {plan_id}")
        return True
    
    def get_plan_history(self, plan_id: str) -> List[PlanState]:
        """获取计划历史"""
        return self.plan_versions.get(plan_id, [])
    
    def get_plan_diff(self, plan_id: str, version1: int, version2: int) -> Dict[str, Any]:
        """获取两个版本之间的差异"""
        history = self.get_plan_history(plan_id)
        
        v1_state = next((s for s in history if s.version == version1), None)
        v2_state = next((s for s in history if s.version == version2), None)
        
        if not v1_state or not v2_state:
            return {}
        
        return {
            "plan_id": plan_id,
            "version1": version1,
            "version2": version2,
            "changes": self._calculate_diff(v1_state.plan_data, v2_state.plan_data)
        }
    
    def _calculate_diff(self, old_data: Dict[str, Any], new_data: Dict[str, Any]) -> Dict[str, Any]:
        """计算两个数据结构的差异"""
        # 简化的差异计算，实际项目中可以使用更复杂的diff算法
        changes = {
            "added": {},
            "removed": {},
            "modified": {}
        }
        
        # 检查添加和修改的字段
        for key, value in new_data.items():
            if key not in old_data:
                changes["added"][key] = value
            elif old_data[key] != value:
                changes["modified"][key] = {
                    "old": old_data[key],
                    "new": value
                }
        
        # 检查删除的字段
        for key, value in old_data.items():
            if key not in new_data:
                changes["removed"][key] = value
        
        return changes
    
    def get_state_summary(self, chat_id: int) -> Dict[str, Any]:
        """获取状态摘要"""
        active_plan = self.get_chat_active_plan(chat_id)
        
        return {
            "chat_id": chat_id,
            "has_active_plan": active_plan is not None,
            "active_plan_id": active_plan.plan_id if active_plan else None,
            "active_plan_title": active_plan.plan_data.get("title") if active_plan else None,
            "active_plan_destination": active_plan.plan_data.get("destination") if active_plan else None,
            "total_plans": len(self.chat_plans.get(chat_id, [])),
            "last_modified": active_plan.last_modified.isoformat() if active_plan else None
        }
    
    def clear_chat_state(self, chat_id: int) -> None:
        """清除聊天的所有状态"""
        if chat_id in self.chat_plans:
            for plan_id in self.chat_plans[chat_id]:
                if plan_id in self.active_plans:
                    del self.active_plans[plan_id]
                if plan_id in self.plan_versions:
                    del self.plan_versions[plan_id]
            del self.chat_plans[chat_id]
        
        logger.info(f"Cleared all state for chat {chat_id}")
    
    def export_state(self, chat_id: int) -> Dict[str, Any]:
        """导出状态数据"""
        active_plan = self.get_chat_active_plan(chat_id)
        
        return {
            "chat_id": chat_id,
            "active_plan": asdict(active_plan) if active_plan else None,
            "all_plans": [asdict(self.active_plans[pid]) for pid in self.chat_plans.get(chat_id, []) if pid in self.active_plans]
        }
    
    def import_state(self, state_data: Dict[str, Any]) -> bool:
        """导入状态数据"""
        try:
            chat_id = state_data["chat_id"]
            
            # 清除现有状态
            self.clear_chat_state(chat_id)
            
            # 导入新状态
            if state_data.get("active_plan"):
                plan_data = state_data["active_plan"]
                plan_id = plan_data["plan_id"]
                
                state = PlanState(
                    plan_id=plan_id,
                    plan_data=plan_data["plan_data"],
                    last_modified=datetime.fromisoformat(plan_data["last_modified"]),
                    version=plan_data["version"],
                    chat_id=chat_id,
                    is_active=plan_data["is_active"]
                )
                
                self.active_plans[plan_id] = state
                self.plan_versions[plan_id] = [state]
                self.chat_plans[chat_id] = [plan_id]
            
            logger.info(f"Imported state for chat {chat_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to import state: {e}")
            return False


# 全局状态管理器实例
state_manager = StateManager()





