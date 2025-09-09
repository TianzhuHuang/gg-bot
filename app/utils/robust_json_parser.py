"""
稳健的JSON解析器 - 增强容错和修复机制
实现多层级的JSON修复策略
"""
import json
import re
import logging
from typing import Dict, Any, Optional, List, Tuple
from app.utils.json_parser import JSONParser

logger = logging.getLogger(__name__)


class RobustJSONParser:
    """稳健的JSON解析器，支持多层级的容错和修复"""
    
    def __init__(self):
        self.original_parser = JSONParser()
        self.repair_attempts = 0
        self.max_repair_attempts = 3
    
    def parse_dual_channel_response(self, response: str) -> Tuple[str, Optional[Dict[str, Any]]]:
        """
        解析双通道响应，分离自然语言和JSON部分
        
        Returns:
            Tuple[str, Optional[Dict]]: (自然语言部分, 解析后的JSON或None)
        """
        try:
            # 分离自然语言和JSON部分
            if "---" in response:
                parts = response.split("---", 1)
                natural_language = parts[0].strip()
                json_part = parts[1].strip()
            else:
                # 如果没有分隔符，尝试从响应中提取JSON
                natural_language = response
                json_part = self._extract_json_from_text(response)
            
            if not json_part:
                logger.warning("No JSON part found in response")
                return natural_language, None
            
            # 解析JSON
            parsed_json = self._robust_json_parse(json_part)
            return natural_language, parsed_json
            
        except Exception as e:
            logger.error(f"Error parsing dual channel response: {e}")
            return response, None
    
    def _extract_json_from_text(self, text: str) -> Optional[str]:
        """从文本中提取JSON部分"""
        try:
            # 查找JSON对象
            json_patterns = [
                r'\{.*\}',  # 简单对象
                r'\[.*\]',  # 简单数组
                r'```json\s*(.*?)\s*```',  # 代码块
                r'```\s*(.*?)\s*```',  # 通用代码块
            ]
            
            for pattern in json_patterns:
                matches = re.findall(pattern, text, re.DOTALL)
                for match in matches:
                    if self._looks_like_json(match):
                        return match.strip()
            
            return None
            
        except Exception as e:
            logger.error(f"Error extracting JSON from text: {e}")
            return None
    
    def _looks_like_json(self, text: str) -> bool:
        """判断文本是否看起来像JSON"""
        text = text.strip()
        return (text.startswith('{') and text.endswith('}')) or \
               (text.startswith('[') and text.endswith(']'))
    
    def _robust_json_parse(self, json_text: str) -> Optional[Dict[str, Any]]:
        """
        稳健的JSON解析，支持多层级的修复策略
        """
        self.repair_attempts = 0
        
        # 策略1: 直接解析
        result = self._try_direct_parse(json_text)
        if result is not None:
            return result
        
        # 策略2: 基础清理后解析
        cleaned = self._basic_cleanup(json_text)
        result = self._try_direct_parse(cleaned)
        if result is not None:
            logger.info("JSON parsed after basic cleanup")
            return result
        
        # 策略3: 高级修复后解析
        repaired = self._advanced_repair(json_text)
        result = self._try_direct_parse(repaired)
        if result is not None:
            logger.info("JSON parsed after advanced repair")
            return result
        
        # 策略4: 使用LLM修复
        llm_repaired = self._llm_repair(json_text)
        result = self._try_direct_parse(llm_repaired)
        if result is not None:
            logger.info("JSON parsed after LLM repair")
            return result
        
        # 策略5: 创建fallback结构
        logger.warning("All JSON repair strategies failed, creating fallback structure")
        return self._create_fallback_structure(json_text)
    
    def _try_direct_parse(self, json_text: str) -> Optional[Dict[str, Any]]:
        """尝试直接解析JSON"""
        try:
            return json.loads(json_text)
        except json.JSONDecodeError:
            return None
    
    def _basic_cleanup(self, json_text: str) -> str:
        """基础清理：移除注释、多余空格等"""
        try:
            # 移除单行注释
            json_text = re.sub(r'//.*$', '', json_text, flags=re.MULTILINE)
            
            # 移除多行注释
            json_text = re.sub(r'/\*.*?\*/', '', json_text, flags=re.DOTALL)
            
            # 移除多余的逗号
            json_text = re.sub(r',\s*}', '}', json_text)
            json_text = re.sub(r',\s*]', ']', json_text)
            
            # 修复单引号为双引号
            json_text = re.sub(r"'([^']*)'", r'"\1"', json_text)
            
            # 移除多余的空格和换行
            json_text = re.sub(r'\s+', ' ', json_text)
            
            return json_text.strip()
            
        except Exception as e:
            logger.error(f"Error in basic cleanup: {e}")
            return json_text
    
    def _advanced_repair(self, json_text: str) -> str:
        """高级修复：处理复杂的JSON格式问题"""
        try:
            # 修复缺失的引号
            json_text = self._fix_missing_quotes(json_text)
            
            # 修复缺失的逗号
            json_text = self._fix_missing_commas(json_text)
            
            # 修复缺失的括号
            json_text = self._fix_missing_brackets(json_text)
            
            # 修复布尔值和null值
            json_text = self._fix_boolean_and_null(json_text)
            
            return json_text
            
        except Exception as e:
            logger.error(f"Error in advanced repair: {e}")
            return json_text
    
    def _fix_missing_quotes(self, json_text: str) -> str:
        """修复缺失的引号"""
        # 为未加引号的键添加引号
        json_text = re.sub(r'(\w+):', r'"\1":', json_text)
        return json_text
    
    def _fix_missing_commas(self, json_text: str) -> str:
        """修复缺失的逗号"""
        # 在对象属性之间添加逗号
        json_text = re.sub(r'"\s*\n\s*"', '",\n"', json_text)
        json_text = re.sub(r'}\s*\n\s*"', '},\n"', json_text)
        json_text = re.sub(r']\s*\n\s*"', '],\n"', json_text)
        return json_text
    
    def _fix_missing_brackets(self, json_text: str) -> str:
        """修复缺失的括号"""
        # 计算括号平衡
        open_braces = json_text.count('{')
        close_braces = json_text.count('}')
        open_brackets = json_text.count('[')
        close_brackets = json_text.count(']')
        
        # 添加缺失的右括号
        if open_braces > close_braces:
            json_text += '}' * (open_braces - close_braces)
        if open_brackets > close_brackets:
            json_text += ']' * (open_brackets - close_brackets)
        
        return json_text
    
    def _fix_boolean_and_null(self, json_text: str) -> str:
        """修复布尔值和null值"""
        # 修复布尔值
        json_text = re.sub(r'\bTrue\b', 'true', json_text)
        json_text = re.sub(r'\bFalse\b', 'false', json_text)
        json_text = re.sub(r'\bNone\b', 'null', json_text)
        
        return json_text
    
    def _llm_repair(self, json_text: str) -> str:
        """使用LLM修复JSON（如果可用）"""
        try:
            # 这里可以集成LLM来修复JSON
            # 暂时返回原始文本
            logger.info("LLM repair not implemented yet, returning original text")
            return json_text
            
        except Exception as e:
            logger.error(f"Error in LLM repair: {e}")
            return json_text
    
    def _create_fallback_structure(self, json_text: str) -> Dict[str, Any]:
        """创建fallback结构，当所有修复策略都失败时"""
        try:
            # 尝试提取关键信息
            extracted_info = self._extract_key_info(json_text)
            
            # 创建基本的fallback结构
            fallback = {
                "id": f"trip_fallback_{int(__import__('time').time())}",
                "title": extracted_info.get("title", "旅行计划"),
                "destination": extracted_info.get("destination", "未知目的地"),
                "duration": extracted_info.get("duration", "待定"),
                "travel_type": extracted_info.get("travel_type", "family"),
                "budget_level": extracted_info.get("budget_level", "moderate"),
                "overview": extracted_info.get("overview", "详细信息请参考原始回复"),
                "itinerary": self._create_basic_itinerary(extracted_info),
                "created_by": "system"
            }
            
            return fallback
            
        except Exception as e:
            logger.error(f"Error creating fallback structure: {e}")
            return {
                "id": f"trip_fallback_{int(__import__('time').time())}",
                "title": "旅行计划",
                "destination": "未知目的地",
                "duration": "待定",
                "travel_type": "family",
                "budget_level": "moderate",
                "overview": "解析失败，请重新输入",
                "itinerary": [],
                "created_by": "system"
            }
    
    def _extract_key_info(self, text: str) -> Dict[str, Any]:
        """从文本中提取关键信息"""
        info = {}
        
        try:
            # 提取目的地
            destination_patterns = [
                r'目的地["\']?\s*:\s*["\']?([^"\'}\s]+)',
                r'destination["\']?\s*:\s*["\']?([^"\'}\s]+)',
                r'去([^，。\s]+)',
                r'到([^，。\s]+)',
            ]
            
            for pattern in destination_patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    info["destination"] = match.group(1)
                    break
            
            # 提取天数
            duration_patterns = [
                r'天数["\']?\s*:\s*["\']?([^"\'}\s]+)',
                r'duration["\']?\s*:\s*["\']?([^"\'}\s]+)',
                r'(\d+)天',
                r'(\d+)\s*days?',
            ]
            
            for pattern in duration_patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    info["duration"] = match.group(1)
                    break
            
            # 提取标题
            title_patterns = [
                r'标题["\']?\s*:\s*["\']?([^"\'}\n]+)',
                r'title["\']?\s*:\s*["\']?([^"\'}\n]+)',
            ]
            
            for pattern in title_patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    info["title"] = match.group(1)
                    break
            
        except Exception as e:
            logger.error(f"Error extracting key info: {e}")
        
        return info
    
    def _create_basic_itinerary(self, info: Dict[str, Any]) -> List[Dict[str, Any]]:
        """创建基本的行程结构"""
        try:
            destination = info.get("destination", "目的地")
            duration = info.get("duration", "待定")
            
            # 创建基本的行程结构
            itinerary = []
            for i in range(1, 4):  # 默认3天
                day = {
                    "day": i,
                    "theme": f"第{i}天活动",
                    "activities": [
                        {
                            "name": f"{destination}探索活动",
                            "type": "sightseeing",
                            "location": destination,
                            "duration": "全天",
                            "cost": "待定",
                            "description": f"第{i}天的详细安排",
                            "tips": "请查看完整行程详情",
                            "booking_required": False
                        }
                    ],
                    "meals": [],
                    "transportation": [],
                    "estimated_cost": "待定",
                    "tips": "详细信息请参考原始回复"
                }
                itinerary.append(day)
            
            return itinerary
            
        except Exception as e:
            logger.error(f"Error creating basic itinerary: {e}")
            return []
    
    def parse_with_retry(self, json_text: str, max_retries: int = 3) -> Optional[Dict[str, Any]]:
        """带重试的解析"""
        for attempt in range(max_retries):
            try:
                result = self._robust_json_parse(json_text)
                if result is not None:
                    return result
                
                # 如果失败，等待一下再重试
                if attempt < max_retries - 1:
                    import time
                    time.sleep(0.1)
                    
            except Exception as e:
                logger.error(f"Parse attempt {attempt + 1} failed: {e}")
        
        return None


# 全局实例
robust_json_parser = RobustJSONParser()



