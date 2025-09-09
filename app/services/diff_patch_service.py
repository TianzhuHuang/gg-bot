import logging
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass
from enum import Enum
import json

logger = logging.getLogger(__name__)


class OperationType(Enum):
    """操作类型枚举"""
    ADD = "add"
    REMOVE = "remove"
    UPDATE = "update"
    REPLACE = "replace"


@dataclass
class PatchOperation:
    """补丁操作"""
    operation: OperationType
    target_path: str  # 例如: "itinerary.0.activities" 或 "itinerary.1.theme"
    content: Optional[Dict[str, Any]] = None  # 要添加/更新的内容
    index: Optional[int] = None  # 在列表中的位置
    condition: Optional[str] = None  # 条件描述


class DiffPatchService:
    """Diff/Patch 服务 - 让 LLM 输出修改指令而不是重写整个 JSON"""
    
    def __init__(self):
        self.operation_schema = {
            "type": "object",
            "properties": {
                "operations": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "operation": {
                                "type": "string",
                                "enum": ["add", "remove", "update", "replace"]
                            },
                            "target_path": {
                                "type": "string",
                                "description": "目标路径，如 itinerary.0.activities 或 itinerary.1.theme"
                            },
                            "content": {
                                "type": "object",
                                "description": "要添加或更新的内容"
                            },
                            "index": {
                                "type": "integer",
                                "description": "在列表中的位置（可选）"
                            },
                            "condition": {
                                "type": "string",
                                "description": "操作条件描述（可选）"
                            }
                        },
                        "required": ["operation", "target_path"]
                    }
                },
                "reasoning": {
                    "type": "string",
                    "description": "操作原因说明"
                }
            },
            "required": ["operations"]
        }
    
    def get_patch_system_prompt(self, current_plan: Dict[str, Any], user_request: str) -> str:
        """生成补丁模式的系统提示"""
        return f"""你是一个专业的旅行计划修改助手。用户想要修改现有的旅行计划。

当前计划信息：
{json.dumps(current_plan, ensure_ascii=False, indent=2)}

用户请求：{user_request}

重要规则：
1. 不要重写整个计划，只输出具体的修改指令
2. 保持现有内容不变，只修改用户明确要求的部分
3. 如果用户说"加入"或"添加"，使用 "add" 操作
4. 如果用户说"删除"或"移除"，使用 "remove" 操作
5. 如果用户说"修改"或"更新"，使用 "update" 操作
6. 如果用户说"替换"，使用 "replace" 操作

目标路径格式：
- 添加活动到第一天：itinerary.0.activities
- 添加活动到第二天：itinerary.1.activities
- 修改第一天主题：itinerary.0.theme
- 修改计划标题：title
- 修改目的地：destination

请分析用户请求，输出相应的修改指令。"""

    def apply_patch(self, original_plan: Dict[str, Any], operations: List[Dict[str, Any]]) -> Dict[str, Any]:
        """应用补丁操作到原始计划"""
        import copy
        modified_plan = copy.deepcopy(original_plan)
        
        for op in operations:
            try:
                self._apply_single_operation(modified_plan, op)
                logger.info(f"Applied operation: {op['operation']} to {op['target_path']}")
            except Exception as e:
                logger.error(f"Failed to apply operation {op}: {e}")
                continue
        
        return modified_plan
    
    def _apply_single_operation(self, plan: Dict[str, Any], operation: Dict[str, Any]) -> None:
        """应用单个操作"""
        op_type = operation["operation"]
        target_path = operation["target_path"]
        content = operation.get("content")
        index = operation.get("index")
        
        # 解析路径
        path_parts = target_path.split(".")
        current = plan
        
        # 导航到目标位置
        for part in path_parts[:-1]:
            if part.isdigit():
                current = current[int(part)]
            else:
                current = current[part]
        
        final_key = path_parts[-1]
        
        if op_type == "add":
            if final_key.isdigit():
                # 在列表中插入
                target_list = current
                insert_index = int(final_key) if index is None else index
                if content:
                    target_list.insert(insert_index, content)
            else:
                # 在对象中添加
                if content:
                    current[final_key] = content
                    
        elif op_type == "remove":
            if final_key.isdigit():
                # 从列表中删除
                target_list = current
                remove_index = int(final_key) if index is None else index
                if 0 <= remove_index < len(target_list):
                    target_list.pop(remove_index)
            else:
                # 从对象中删除
                if final_key in current:
                    del current[final_key]
                    
        elif op_type == "update":
            if content:
                if final_key.isdigit():
                    # 更新列表中的项
                    target_list = current
                    update_index = int(final_key) if index is None else index
                    if 0 <= update_index < len(target_list):
                        target_list[update_index].update(content)
                else:
                    # 更新对象中的值
                    if isinstance(current.get(final_key), dict):
                        current[final_key].update(content)
                    else:
                        current[final_key] = content
                        
        elif op_type == "replace":
            if content:
                if final_key.isdigit():
                    # 替换列表中的项
                    target_list = current
                    replace_index = int(final_key) if index is None else index
                    if 0 <= replace_index < len(target_list):
                        target_list[replace_index] = content
                else:
                    # 替换对象中的值
                    current[final_key] = content

    def create_add_activity_patch(self, day_index: int, activity: Dict[str, Any]) -> List[Dict[str, Any]]:
        """创建添加活动的补丁"""
        return [{
            "operation": "add",
            "target_path": f"itinerary.{day_index}.activities",
            "content": activity,
            "condition": f"添加活动到第{day_index + 1}天"
        }]
    
    def create_update_theme_patch(self, day_index: int, new_theme: str) -> List[Dict[str, Any]]:
        """创建更新主题的补丁"""
        return [{
            "operation": "update",
            "target_path": f"itinerary.{day_index}.theme",
            "content": new_theme,
            "condition": f"更新第{day_index + 1}天主题"
        }]
    
    def create_remove_activity_patch(self, day_index: int, activity_index: int) -> List[Dict[str, Any]]:
        """创建删除活动的补丁"""
        return [{
            "operation": "remove",
            "target_path": f"itinerary.{day_index}.activities",
            "index": activity_index,
            "condition": f"从第{day_index + 1}天删除活动"
        }]


# 全局实例
diff_patch_service = DiffPatchService()





