"""
活跃行程管理服务
实现单活跃行程模式，管理用户的当前活跃行程和历史行程
"""
import logging
import uuid
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from app.models.travel_plan import TravelPlan
from app.services.plan_storage import plan_storage
from app.services.file_storage import file_storage

logger = logging.getLogger(__name__)


class ActiveTripManager:
    """活跃行程管理器"""
    
    def __init__(self):
        self.logger = logger
        
    def get_active_trip(self, chat_id: int) -> Optional[TravelPlan]:
        """获取用户的活跃行程"""
        try:
            # 从文件存储中获取活跃行程
            active_plan = file_storage.get_active_plan(chat_id)
            if active_plan:
                return active_plan
            
            # 如果没有活跃行程，尝试获取最新的行程作为活跃行程
            chat_plans = file_storage.get_chat_plans(chat_id)
            if chat_plans:
                latest_plan = file_storage.get_plan(chat_plans[0].id)
                if latest_plan:
                    # 将最新行程设为活跃行程
                    self.set_active_trip(chat_id, latest_plan.id)
                    return latest_plan
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error getting active trip for chat {chat_id}: {e}")
            return None
    
    def set_active_trip(self, chat_id: int, plan_id: str) -> bool:
        """设置活跃行程"""
        try:
            # 更新文件存储中的活跃行程标记
            return file_storage.set_active_plan(chat_id, plan_id)
        except Exception as e:
            self.logger.error(f"Error setting active trip for chat {chat_id}: {e}")
            return False
    
    def create_new_active_trip(self, chat_id: int, plan: TravelPlan) -> str:
        """创建新的活跃行程，归档旧行程"""
        try:
            # 1. 获取当前活跃行程
            current_active = self.get_active_trip(chat_id)
            
            # 2. 如果有当前活跃行程，将其归档
            if current_active:
                self._archive_trip(current_active.id)
                self.logger.info(f"Archived previous active trip {current_active.id} for chat {chat_id}")
            
            # 3. 保存新行程
            plan_id = file_storage.save_plan(plan)
            
            # 4. 设置新行程为活跃行程
            self.set_active_trip(chat_id, plan_id)
            
            self.logger.info(f"Created new active trip {plan_id} for chat {chat_id}")
            return plan_id
            
        except Exception as e:
            self.logger.error(f"Error creating new active trip for chat {chat_id}: {e}")
            return None
    
    def update_active_trip(self, chat_id: int, plan: TravelPlan) -> str:
        """更新活跃行程"""
        try:
            # 获取当前活跃行程
            current_active = self.get_active_trip(chat_id)
            
            if current_active:
                # 更新现有活跃行程
                plan.id = current_active.id
                plan.version = current_active.version + 1
                plan_id = file_storage.save_plan(plan)
                self.logger.info(f"Updated active trip {plan_id} for chat {chat_id}")
                return plan_id
            else:
                # 没有活跃行程，创建新的
                return self.create_new_active_trip(chat_id, plan)
                
        except Exception as e:
            self.logger.error(f"Error updating active trip for chat {chat_id}: {e}")
            return None
    
    def _archive_trip(self, plan_id: str) -> bool:
        """归档行程"""
        try:
            plan = file_storage.get_plan(plan_id)
            if plan:
                # 在行程标题中添加归档标记
                if not plan.title.startswith("[已归档]"):
                    plan.title = f"[已归档] {plan.title}"
                    file_storage.save_plan(plan)
                return True
            return False
        except Exception as e:
            self.logger.error(f"Error archiving trip {plan_id}: {e}")
            return False
    
    def should_create_new_trip(self, message: str, current_trip: Optional[TravelPlan] = None) -> Tuple[bool, str]:
        """
        判断是否应该创建新行程
        
        Returns:
            Tuple[bool, str]: (是否创建新行程, 原因说明)
        """
        try:
            # 检查明确的新建行程指令
            new_trip_keywords = [
                "新建行程", "另开一个行程", "单独规划", "新的行程", "重新规划",
                "帮我新建", "创建新行程", "开始新的", "重新开始"
            ]
            
            message_lower = message.lower()
            for keyword in new_trip_keywords:
                if keyword in message_lower:
                    return True, f"用户明确要求新建行程: '{keyword}'"
            
            # 如果没有当前行程，默认创建新行程
            if not current_trip:
                return True, "没有当前活跃行程，创建新行程"
            
            # 检查目的地差异
            destination_conflict = self._check_destination_conflict(message, current_trip)
            if destination_conflict:
                return False, f"目的地差异过大，需要用户确认: {destination_conflict}"
            
            # 默认更新当前活跃行程
            return False, "更新当前活跃行程"
            
        except Exception as e:
            self.logger.error(f"Error checking if should create new trip: {e}")
            return False, "错误，默认更新当前行程"
    
    def _check_destination_conflict(self, message: str, current_trip: TravelPlan) -> Optional[str]:
        """检查目的地冲突"""
        try:
            # 常见目的地关键词
            destinations = {
                "东京": ["东京", "tokyo", "日本"],
                "巴黎": ["巴黎", "paris", "法国"],
                "纽约": ["纽约", "new york", "美国"],
                "伦敦": ["伦敦", "london", "英国"],
                "首尔": ["首尔", "seoul", "韩国"],
                "曼谷": ["曼谷", "bangkok", "泰国"],
                "新加坡": ["新加坡", "singapore"],
                "香港": ["香港", "hong kong"],
                "台北": ["台北", "taipei", "台湾"],
                "上海": ["上海", "shanghai"],
                "北京": ["北京", "beijing"],
                "广州": ["广州", "guangzhou"],
                "深圳": ["深圳", "shenzhen"],
                "成都": ["成都", "chengdu"],
                "杭州": ["杭州", "hangzhou"],
                "南京": ["南京", "nanjing"],
                "武汉": ["武汉", "wuhan"],
                "西安": ["西安", "xian"],
                "青岛": ["青岛", "qingdao"],
                "大连": ["大连", "dalian"],
                "厦门": ["厦门", "xiamen"],
                "苏州": ["苏州", "suzhou"],
                "无锡": ["无锡", "wuxi"],
                "宁波": ["宁波", "ningbo"],
                "温州": ["温州", "wenzhou"],
                "福州": ["福州", "fuzhou"],
                "济南": ["济南", "jinan"],
                "郑州": ["郑州", "zhengzhou"],
                "长沙": ["长沙", "changsha"],
                "南昌": ["南昌", "nanchang"],
                "合肥": ["合肥", "hefei"],
                "石家庄": ["石家庄", "shijiazhuang"],
                "太原": ["太原", "taiyuan"],
                "呼和浩特": ["呼和浩特", "hohhot"],
                "沈阳": ["沈阳", "shenyang"],
                "长春": ["长春", "changchun"],
                "哈尔滨": ["哈尔滨", "harbin"],
                "兰州": ["兰州", "lanzhou"],
                "西宁": ["西宁", "xining"],
                "银川": ["银川", "yinchuan"],
                "乌鲁木齐": ["乌鲁木齐", "urumqi"],
                "拉萨": ["拉萨", "lhasa"],
                "昆明": ["昆明", "kunming"],
                "贵阳": ["贵阳", "guiyang"],
                "南宁": ["南宁", "nanning"],
                "海口": ["海口", "haikou"],
                "三亚": ["三亚", "sanya"],
                "北海": ["北海", "beihai"],
                "桂林": ["桂林", "guilin"],
                "阳朔": ["阳朔", "yangshuo"],
                "张家界": ["张家界", "zhangjiajie"],
                "凤凰": ["凤凰", "fenghuang"],
                "丽江": ["丽江", "lijiang"],
                "大理": ["大理", "dali"],
                "香格里拉": ["香格里拉", "shangri-la"],
                "九寨沟": ["九寨沟", "jiuzhaigou"],
                "黄龙": ["黄龙", "huanglong"],
                "峨眉山": ["峨眉山", "emei"],
                "乐山": ["乐山", "leshan"],
                "都江堰": ["都江堰", "dujiangyan"],
                "青城山": ["青城山", "qingcheng"],
                "武当山": ["武当山", "wudang"],
                "泰山": ["泰山", "taishan"],
                "华山": ["华山", "huashan"],
                "嵩山": ["嵩山", "songshan"],
                "恒山": ["恒山", "hengshan"],
                "衡山": ["衡山", "hengshan"],
                "黄山": ["黄山", "huangshan"],
                "庐山": ["庐山", "lushan"],
                "武夷山": ["武夷山", "wuyi"],
                "雁荡山": ["雁荡山", "yandang"],
                "普陀山": ["普陀山", "putuo"],
                "五台山": ["五台山", "wutai"],
                "九华山": ["九华山", "jiuhua"],
                "峨眉山": ["峨眉山", "emei"],
                "青城山": ["青城山", "qingcheng"],
                "武当山": ["武当山", "wudang"],
                "泰山": ["泰山", "taishan"],
                "华山": ["华山", "huashan"],
                "嵩山": ["嵩山", "songshan"],
                "恒山": ["恒山", "hengshan"],
                "衡山": ["衡山", "hengshan"],
                "黄山": ["黄山", "huangshan"],
                "庐山": ["庐山", "lushan"],
                "武夷山": ["武夷山", "wuyi"],
                "雁荡山": ["雁荡山", "yandang"],
                "普陀山": ["普陀山", "putuo"],
                "五台山": ["五台山", "wutai"],
                "九华山": ["九华山", "jiuhua"]
            }
            
            message_lower = message.lower()
            current_destination = current_trip.destination.lower()
            
            # 检查消息中提到的目的地
            mentioned_destinations = []
            for dest, keywords in destinations.items():
                for keyword in keywords:
                    if keyword.lower() in message_lower:
                        mentioned_destinations.append(dest)
                        break
            
            # 检查当前行程的目的地
            current_destinations = []
            for dest, keywords in destinations.items():
                for keyword in keywords:
                    if keyword.lower() in current_destination:
                        current_destinations.append(dest)
                        break
            
            # 如果提到的目的地与当前行程目的地不同，返回冲突信息
            if mentioned_destinations and current_destinations:
                if not any(dest in current_destinations for dest in mentioned_destinations):
                    return f"当前行程目的地: {', '.join(current_destinations)}, 新提到目的地: {', '.join(mentioned_destinations)}"
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error checking destination conflict: {e}")
            return None
    
    def get_trip_history(self, chat_id: int) -> List[TravelPlan]:
        """获取行程历史（包括活跃和已归档的行程）"""
        try:
            chat_plans = file_storage.get_chat_plans(chat_id)
            history = []
            
            for plan_summary in chat_plans:
                plan = file_storage.get_plan(plan_summary.id)
                if plan:
                    history.append(plan)
            
            return history
            
        except Exception as e:
            self.logger.error(f"Error getting trip history for chat {chat_id}: {e}")
            return []


# 全局实例
active_trip_manager = ActiveTripManager()
