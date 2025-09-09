"""
旅行规划DSL（领域专用语言）
提供更宽松的语法，减少LLM格式错误
"""
import re
import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime

logger = logging.getLogger(__name__)


class TravelDSL:
    """旅行规划领域专用语言解析器"""
    
    def __init__(self):
        self.commands = {
            'ADD_DESTINATION': self._parse_add_destination,
            'ADD_ACTIVITY': self._parse_add_activity,
            'ADD_FLIGHT': self._parse_add_flight,
            'ADD_HOTEL': self._parse_add_hotel,
            'SET_DURATION': self._parse_set_duration,
            'SET_BUDGET': self._parse_set_budget,
            'SET_DATES': self._parse_set_dates,
            'ADD_MEAL': self._parse_add_meal,
            'ADD_TRANSPORT': self._parse_add_transport,
        }
    
    def parse_dsl_commands(self, dsl_text: str) -> Dict[str, Any]:
        """
        解析DSL命令并转换为结构化数据
        
        Args:
            dsl_text: DSL格式的文本
            
        Returns:
            解析后的结构化数据
        """
        try:
            # 清理输入文本
            dsl_text = self._clean_dsl_text(dsl_text)
            
            # 解析命令
            commands = self._extract_commands(dsl_text)
            
            # 执行命令并构建结果
            result = self._execute_commands(commands)
            
            return result
            
        except Exception as e:
            logger.error(f"Error parsing DSL commands: {e}")
            return self._create_fallback_result()
    
    def _clean_dsl_text(self, text: str) -> str:
        """清理DSL文本"""
        # 移除多余的空格和换行
        text = re.sub(r'\s+', ' ', text)
        # 移除特殊字符
        text = re.sub(r'[^\w\s:(),"-]', '', text)
        return text.strip()
    
    def _extract_commands(self, text: str) -> List[Dict[str, Any]]:
        """从文本中提取DSL命令"""
        commands = []
        
        # 命令模式
        command_patterns = [
            r'ADD_DESTINATION\s*\(\s*["\']?([^"\'()]+)["\']?\s*\)',
            r'ADD_ACTIVITY\s*\(\s*["\']?([^"\'()]+)["\']?\s*,\s*["\']?([^"\'()]+)["\']?\s*,\s*["\']?([^"\'()]+)["\']?\s*\)',
            r'ADD_FLIGHT\s*\(\s*["\']?([^"\'()]+)["\']?\s*,\s*["\']?([^"\'()]+)["\']?\s*,\s*["\']?([^"\'()]+)["\']?\s*\)',
            r'ADD_HOTEL\s*\(\s*["\']?([^"\'()]+)["\']?\s*,\s*["\']?([^"\'()]+)["\']?\s*,\s*["\']?([^"\'()]+)["\']?\s*\)',
            r'SET_DURATION\s*\(\s*["\']?([^"\'()]+)["\']?\s*\)',
            r'SET_BUDGET\s*\(\s*["\']?([^"\'()]+)["\']?\s*\)',
            r'SET_DATES\s*\(\s*["\']?([^"\'()]+)["\']?\s*\)',
            r'ADD_MEAL\s*\(\s*["\']?([^"\'()]+)["\']?\s*,\s*["\']?([^"\'()]+)["\']?\s*\)',
            r'ADD_TRANSPORT\s*\(\s*["\']?([^"\'()]+)["\']?\s*,\s*["\']?([^"\'()]+)["\']?\s*\)',
        ]
        
        for pattern in command_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                command_type = match.group(0).split('(')[0].strip()
                args = [arg.strip().strip('"\'') for arg in match.group(0).split('(')[1].rstrip(')').split(',')]
                
                commands.append({
                    'type': command_type,
                    'args': args,
                    'full_match': match.group(0)
                })
        
        return commands
    
    def _execute_commands(self, commands: List[Dict[str, Any]]) -> Dict[str, Any]:
        """执行DSL命令并构建结果"""
        result = {
            'trip_info': {
                'title': '旅行计划',
                'destination': None,
                'duration': None,
                'travel_type': 'family',
                'budget_level': 'moderate',
                'overview': '基于DSL生成的旅行计划'
            },
            'itinerary': [],
            'flights': [],
            'hotels': [],
            'meals': [],
            'transportation': []
        }
        
        current_day = 1
        day_activities = []
        
        for command in commands:
            command_type = command['type']
            args = command['args']
            
            if command_type in self.commands:
                try:
                    parsed = self.commands[command_type](args)
                    if parsed:
                        # 根据命令类型更新结果
                        if command_type == 'ADD_DESTINATION':
                            result['trip_info']['destination'] = parsed
                        elif command_type == 'SET_DURATION':
                            result['trip_info']['duration'] = parsed
                        elif command_type == 'SET_BUDGET':
                            result['trip_info']['budget_level'] = parsed
                        elif command_type == 'ADD_ACTIVITY':
                            day_activities.append(parsed)
                        elif command_type == 'ADD_FLIGHT':
                            result['flights'].append(parsed)
                        elif command_type == 'ADD_HOTEL':
                            result['hotels'].append(parsed)
                        elif command_type == 'ADD_MEAL':
                            result['meals'].append(parsed)
                        elif command_type == 'ADD_TRANSPORT':
                            result['transportation'].append(parsed)
                        
                except Exception as e:
                    logger.error(f"Error executing command {command_type}: {e}")
        
        # 构建行程
        if day_activities:
            result['itinerary'] = self._build_itinerary(day_activities)
        
        return result
    
    def _parse_add_destination(self, args: List[str]) -> Optional[str]:
        """解析ADD_DESTINATION命令"""
        if args and len(args) >= 1:
            return args[0]
        return None
    
    def _parse_add_activity(self, args: List[str]) -> Optional[Dict[str, Any]]:
        """解析ADD_ACTIVITY命令"""
        if len(args) >= 3:
            return {
                'name': args[0],
                'type': args[1],
                'location': args[2],
                'duration': args[3] if len(args) > 3 else '待定',
                'cost': args[4] if len(args) > 4 else '待定',
                'description': f"{args[0]}的详细安排",
                'tips': '请查看完整行程详情',
                'booking_required': False
            }
        return None
    
    def _parse_add_flight(self, args: List[str]) -> Optional[Dict[str, Any]]:
        """解析ADD_FLIGHT命令"""
        if len(args) >= 3:
            # 解析航班信息，格式：航班号, 路线, 时间
            flight_number = args[0]
            route = args[1]
            time_info = args[2]
            
            # 解析路线
            if '→' in route or '->' in route:
                parts = re.split(r'[→->]', route)
                if len(parts) >= 2:
                    departure = parts[0].strip()
                    arrival = parts[1].strip()
                else:
                    departure = arrival = route
            else:
                departure = arrival = route
            
            # 解析时间
            time_parts = time_info.split('-') if '-' in time_info else [time_info, time_info]
            
            return {
                'flight_number': flight_number,
                'departure_airport': departure,
                'arrival_airport': arrival,
                'departure_time': time_parts[0] if len(time_parts) > 0 else '待定',
                'arrival_time': time_parts[1] if len(time_parts) > 1 else '待定',
                'price_range': args[3] if len(args) > 3 else '待定'
            }
        return None
    
    def _parse_add_hotel(self, args: List[str]) -> Optional[Dict[str, Any]]:
        """解析ADD_HOTEL命令"""
        if len(args) >= 3:
            return {
                'name': args[0],
                'location': args[1],
                'price_range': args[2],
                'type': 'hotel',
                'rating': None,
                'amenities': [],
                'booking_notes': '请提前预订'
            }
        return None
    
    def _parse_set_duration(self, args: List[str]) -> Optional[str]:
        """解析SET_DURATION命令"""
        if args and len(args) >= 1:
            return args[0]
        return None
    
    def _parse_set_budget(self, args: List[str]) -> Optional[str]:
        """解析SET_BUDGET命令"""
        if args and len(args) >= 1:
            budget = args[0].lower()
            if 'budget' in budget or '经济' in budget:
                return 'budget'
            elif 'luxury' in budget or '豪华' in budget:
                return 'luxury'
            elif 'moderate' in budget or '中等' in budget:
                return 'moderate'
            else:
                return 'moderate'
        return None
    
    def _parse_set_dates(self, args: List[str]) -> Optional[str]:
        """解析SET_DATES命令"""
        if args and len(args) >= 1:
            return args[0]
        return None
    
    def _parse_add_meal(self, args: List[str]) -> Optional[Dict[str, Any]]:
        """解析ADD_MEAL命令"""
        if len(args) >= 2:
            return {
                'name': args[0],
                'location': args[1],
                'type': 'food',
                'cost': args[2] if len(args) > 2 else '待定',
                'description': f"{args[0]}的用餐体验",
                'tips': '建议提前预订',
                'booking_required': False
            }
        return None
    
    def _parse_add_transport(self, args: List[str]) -> Optional[Dict[str, Any]]:
        """解析ADD_TRANSPORT命令"""
        if len(args) >= 2:
            return {
                'type': args[0],
                'description': args[1],
                'cost': args[2] if len(args) > 2 else '待定'
            }
        return None
    
    def _build_itinerary(self, activities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """构建行程"""
        itinerary = []
        current_day = 1
        
        for activity in activities:
            day = {
                'day': current_day,
                'theme': f'第{current_day}天活动',
                'activities': [activity],
                'meals': [],
                'transportation': [],
                'estimated_cost': '待定',
                'tips': '详细信息请参考原始回复'
            }
            itinerary.append(day)
            current_day += 1
        
        return itinerary
    
    def _create_fallback_result(self) -> Dict[str, Any]:
        """创建fallback结果"""
        return {
            'trip_info': {
                'title': '旅行计划',
                'destination': '未知目的地',
                'duration': '待定',
                'travel_type': 'family',
                'budget_level': 'moderate',
                'overview': 'DSL解析失败，请重新输入'
            },
            'itinerary': [],
            'flights': [],
            'hotels': [],
            'meals': [],
            'transportation': []
        }


# DSL示例和模板
DSL_TEMPLATES = {
    'flight_booking': '''
ADD_DESTINATION("东京")
SET_DURATION("5天")
ADD_FLIGHT("NH968", "上海浦东→东京羽田", "10:20-14:00")
ADD_FLIGHT("NH969", "东京羽田→上海浦东", "17:00-20:15")
''',
    
    'basic_itinerary': '''
ADD_DESTINATION("东京")
SET_DURATION("3天")
ADD_ACTIVITY("东京迪士尼乐园", "sightseeing", "千叶县", "全天", "8000日元")
ADD_ACTIVITY("浅草寺", "cultural", "台东区", "上午", "免费")
ADD_ACTIVITY("上野公园", "sightseeing", "上野", "下午", "免费")
''',
    
    'hotel_booking': '''
ADD_DESTINATION("东京")
SET_DURATION("3天")
ADD_HOTEL("东京站酒店", "东京站", "15000日元/晚")
SET_BUDGET("moderate")
'''
}


def generate_dsl_prompt(user_request: str) -> str:
    """
    根据用户请求生成DSL格式的提示词
    
    Args:
        user_request: 用户的旅行请求
        
    Returns:
        DSL格式的提示词
    """
    return f'''
请将以下用户请求转换为DSL命令格式：

用户请求：{user_request}

可用的DSL命令：
- ADD_DESTINATION("目的地")
- SET_DURATION("天数")
- SET_BUDGET("budget|moderate|luxury")
- ADD_ACTIVITY("活动名称", "类型", "地点", "时长", "费用")
- ADD_FLIGHT("航班号", "路线", "时间")
- ADD_HOTEL("酒店名称", "地点", "价格")
- ADD_MEAL("餐厅名称", "地点", "费用")
- ADD_TRANSPORT("交通方式", "描述", "费用")

请输出DSL命令，每行一个命令。
'''


# 全局实例
travel_dsl = TravelDSL()



