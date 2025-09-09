"""
扩展的旅行计划模型 - 整合开源项目最佳实践
包含用户偏好、动态预订、辅助模块和行程元信息
"""
from typing import List, Optional, Dict, Any, Union
from datetime import datetime, date
from pydantic import BaseModel, Field
from enum import Enum


# ==================== 枚举类型 ====================

class TravelPace(str, Enum):
    """旅行节奏"""
    RELAXED = "relaxed"  # 轻松
    MODERATE = "moderate"  # 适中
    PACKED = "packed"  # 紧凑
    INTENSIVE = "intensive"  # 密集


class TransportModePreference(str, Enum):
    """交通方式偏好"""
    DIRECT_FLIGHT = "直飞"
    CONNECTING_FLIGHT = "转机"
    TRAIN = "火车"
    BUS = "巴士"
    CAR_RENTAL = "租车"
    PUBLIC_TRANSPORT = "公共交通"
    WALKING = "步行"


class BookingStatus(str, Enum):
    """预订状态"""
    PENDING = "pending"  # 待预订
    CONFIRMED = "confirmed"  # 已确认
    CANCELLED = "cancelled"  # 已取消
    MODIFIED = "modified"  # 已修改


class BookingType(str, Enum):
    """动态预订类型"""
    FLIGHT = "flight"
    HOTEL = "hotel"
    CAR_RENTAL = "car_rental"
    RESTAURANT_BOOKING = "restaurant_booking"
    ACTIVITY_RESERVATION = "activity_reservation"
    TICKET_BOOKING = "ticket_booking"
    OTHER_BOOKING = "other_booking"


# ==================== 用户偏好模型 ====================

class UserProfile(BaseModel):
    """用户偏好配置"""
    # 基本信息
    user_id: str = Field(..., description="用户ID")
    name: Optional[str] = Field(None, description="用户姓名")
    location: Optional[str] = Field(None, description="用户位置")
    
    # 预算和偏好
    budget_range: str = Field(..., description="预算范围 (e.g., '10000-20000元')")
    accommodation_preferences: List[str] = Field(
        default_factory=list, 
        description="住宿偏好 (e.g., ['温泉酒店', '家庭房', '海景房'])"
    )
    dietary_restrictions: Optional[str] = Field(None, description="饮食限制 (e.g., '素食', '无麸质')")
    travel_pace: TravelPace = Field(default=TravelPace.MODERATE, description="旅行节奏")
    transport_mode_preference: TransportModePreference = Field(
        default=TransportModePreference.DIRECT_FLIGHT, 
        description="交通方式偏好"
    )
    
    # 兴趣爱好
    interests: List[str] = Field(default_factory=list, description="兴趣爱好")
    hobbies: List[str] = Field(default_factory=list, description="爱好")
    food_preferences: List[str] = Field(default_factory=list, description="美食偏好")
    
    # 特殊需求
    accessibility_needs: List[str] = Field(default_factory=list, description="无障碍需求")
    language_preference: str = Field(default="中文", description="语言偏好")
    
    # 元数据
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


# ==================== 动态预订模型 ====================

class BookingDetails(BaseModel):
    """预订详情"""
    booking_id: str = Field(..., description="预订ID")
    booking_type: BookingType = Field(..., description="预订类型")
    status: BookingStatus = Field(default=BookingStatus.PENDING, description="预订状态")
    
    # 基本信息
    name: str = Field(..., description="预订项目名称")
    description: Optional[str] = Field(None, description="描述")
    location: Optional[str] = Field(None, description="位置")
    
    # 时间信息
    start_date: Optional[str] = Field(None, description="开始日期")
    end_date: Optional[str] = Field(None, description="结束日期")
    start_time: Optional[str] = Field(None, description="开始时间")
    end_time: Optional[str] = Field(None, description="结束时间")
    
    # 价格信息
    price: Optional[str] = Field(None, description="价格")
    currency: str = Field(default="CNY", description="货币")
    
    # 联系信息
    contact_info: Dict[str, str] = Field(default_factory=dict, description="联系信息")
    booking_reference: Optional[str] = Field(None, description="预订参考号")
    
    # 链接和备注
    booking_links: Dict[str, str] = Field(default_factory=dict, description="预订链接")
    notes: Optional[str] = Field(None, description="备注")
    
    # 元数据
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class DynamicBookings(BaseModel):
    """动态预订集合"""
    flights: List[BookingDetails] = Field(default_factory=list, description="航班预订")
    hotels: List[BookingDetails] = Field(default_factory=list, description="酒店预订")
    car_rentals: List[BookingDetails] = Field(default_factory=list, description="租车预订")
    restaurant_bookings: List[BookingDetails] = Field(default_factory=list, description="餐厅预订")
    activity_reservations: List[BookingDetails] = Field(default_factory=list, description="活动预订")
    ticket_bookings: List[BookingDetails] = Field(default_factory=list, description="门票预订")
    other_bookings: List[BookingDetails] = Field(default_factory=list, description="其他预订")


# ==================== 辅助模块模型 ====================

class WeatherForecast(BaseModel):
    """天气预报"""
    date: str = Field(..., description="日期")
    location: str = Field(..., description="地点")
    temperature_high: Optional[str] = Field(None, description="最高温度")
    temperature_low: Optional[str] = Field(None, description="最低温度")
    condition: Optional[str] = Field(None, description="天气状况")
    humidity: Optional[str] = Field(None, description="湿度")
    wind_speed: Optional[str] = Field(None, description="风速")
    precipitation_chance: Optional[str] = Field(None, description="降水概率")
    uv_index: Optional[str] = Field(None, description="紫外线指数")
    recommendations: List[str] = Field(default_factory=list, description="天气建议")


class PackingItem(BaseModel):
    """打包清单项目"""
    category: str = Field(..., description="类别 (e.g., '衣物', '电子设备', '洗漱用品')")
    items: List[str] = Field(..., description="物品列表")
    essential: bool = Field(default=False, description="是否必需")
    notes: Optional[str] = Field(None, description="备注")


class PackingList(BaseModel):
    """打包清单"""
    general_items: List[PackingItem] = Field(default_factory=list, description="通用物品")
    seasonal_items: List[PackingItem] = Field(default_factory=list, description="季节性物品")
    activity_specific: List[PackingItem] = Field(default_factory=list, description="活动特定物品")
    documents: List[str] = Field(default_factory=list, description="证件清单")
    tips: List[str] = Field(default_factory=list, description="打包建议")


class MapPin(BaseModel):
    """地图标注"""
    pin_id: str = Field(..., description="标注ID")
    name: str = Field(..., description="标注名称")
    type: str = Field(..., description="标注类型 (e.g., 'attraction', 'restaurant', 'hotel')")
    coordinates: Dict[str, float] = Field(..., description="经纬度坐标")
    address: Optional[str] = Field(None, description="地址")
    description: Optional[str] = Field(None, description="描述")
    google_maps_url: Optional[str] = Field(None, description="Google Maps链接")
    photos: List[str] = Field(default_factory=list, description="照片链接")


class CulturalTips(BaseModel):
    """文化建议"""
    destination: str = Field(..., description="目的地")
    language_tips: List[str] = Field(default_factory=list, description="语言建议")
    etiquette: List[str] = Field(default_factory=list, description="礼仪建议")
    customs: List[str] = Field(default_factory=list, description="风俗习惯")
    dress_code: List[str] = Field(default_factory=list, description="着装要求")
    tipping: List[str] = Field(default_factory=list, description="小费建议")
    safety_tips: List[str] = Field(default_factory=list, description="安全建议")
    local_laws: List[str] = Field(default_factory=list, description="当地法律")


class AuxiliaryModules(BaseModel):
    """辅助模块集合"""
    weather_forecast: List[WeatherForecast] = Field(default_factory=list, description="天气预报")
    packing_list: Optional[PackingList] = Field(None, description="打包清单")
    map_pins: List[MapPin] = Field(default_factory=list, description="地图标注")
    cultural_tips: Optional[CulturalTips] = Field(None, description="文化建议")


# ==================== 行程元信息模型 ====================

class BookingStatusSummary(BaseModel):
    """预订状态汇总"""
    flights: BookingStatus = Field(default=BookingStatus.PENDING, description="航班预订状态")
    hotels: BookingStatus = Field(default=BookingStatus.PENDING, description="酒店预订状态")
    activities: BookingStatus = Field(default=BookingStatus.PENDING, description="活动预订状态")
    transportation: BookingStatus = Field(default=BookingStatus.PENDING, description="交通预订状态")
    overall_progress: float = Field(default=0.0, description="整体进度 (0-100%)")


class TripMetadata(BaseModel):
    """行程元信息"""
    # 预订状态
    booking_status: BookingStatusSummary = Field(default_factory=BookingStatusSummary, description="预订状态")
    
    # 分享和协作
    shareable_link: Optional[str] = Field(None, description="可分享链接")
    collaborators: List[str] = Field(default_factory=list, description="协作者用户ID列表")
    is_public: bool = Field(default=False, description="是否公开")
    
    # 版本控制
    version: int = Field(default=1, description="版本号")
    archived: bool = Field(default=False, description="是否已归档")
    last_modified_by: Optional[str] = Field(None, description="最后修改者")
    
    # 统计信息
    total_bookings: int = Field(default=0, description="总预订数")
    completed_bookings: int = Field(default=0, description="已完成预订数")
    estimated_total_cost: Optional[str] = Field(None, description="预估总费用")
    
    # 时间戳
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    archived_at: Optional[datetime] = Field(None, description="归档时间")


# ==================== 扩展的旅行计划模型 ====================

class ExtendedTravelPlan(BaseModel):
    """扩展的旅行计划 - 整合所有最佳实践"""
    
    # 基本信息
    trip_id: str = Field(..., description="行程ID")
    title: str = Field(..., description="行程标题")
    destination: str = Field(..., description="目的地")
    duration: str = Field(..., description="行程时长")
    travel_dates: Optional[str] = Field(None, description="旅行日期")
    
    # 用户偏好
    user_profile: UserProfile = Field(..., description="用户偏好配置")
    
    # 动态预订
    dynamic_bookings: DynamicBookings = Field(default_factory=DynamicBookings, description="动态预订")
    
    # 辅助模块
    auxiliary_modules: AuxiliaryModules = Field(default_factory=AuxiliaryModules, description="辅助模块")
    
    # 行程元信息
    trip_metadata: TripMetadata = Field(default_factory=TripMetadata, description="行程元信息")
    
    # 传统字段（保持兼容性）
    itinerary: List[Dict[str, Any]] = Field(default_factory=list, description="传统行程格式")
    accommodations: List[Dict[str, Any]] = Field(default_factory=list, description="住宿信息")
    transportation: List[Dict[str, Any]] = Field(default_factory=list, description="交通信息")
    
    # 其他信息
    overview: str = Field(..., description="行程概述")
    total_budget_estimate: str = Field(..., description="总预算估算")
    local_tips: List[str] = Field(default_factory=list, description="当地建议")
    emergency_info: Dict[str, str] = Field(default_factory=dict, description="紧急信息")
    
    # 元数据
    created_by: str = Field(..., description="创建者")
    chat_id: int = Field(..., description="聊天ID")
    tags: List[str] = Field(default_factory=list, description="标签")


# ==================== Function Calling Schema ====================

class FunctionCallingSchema(BaseModel):
    """Function Calling 参数模式"""
    
    # 用户偏好更新
    update_user_profile: Dict[str, Any] = Field(
        default_factory=dict,
        description="更新用户偏好的参数"
    )
    
    # 动态预订操作
    add_booking: Dict[str, Any] = Field(
        default_factory=dict,
        description="添加预订的参数"
    )
    
    update_booking_status: Dict[str, Any] = Field(
        default_factory=dict,
        description="更新预订状态的参数"
    )
    
    # 辅助模块操作
    add_weather_forecast: Dict[str, Any] = Field(
        default_factory=dict,
        description="添加天气预报的参数"
    )
    
    update_packing_list: Dict[str, Any] = Field(
        default_factory=dict,
        description="更新打包清单的参数"
    )
    
    add_map_pin: Dict[str, Any] = Field(
        default_factory=dict,
        description="添加地图标注的参数"
    )
    
    # 行程元信息操作
    update_trip_metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="更新行程元信息的参数"
    )
    
    share_trip: Dict[str, Any] = Field(
        default_factory=dict,
        description="分享行程的参数"
    )


# ==================== 响应模型 ====================

class ExtendedPlanResponse(BaseModel):
    """扩展计划的响应模型"""
    success: bool = Field(..., description="是否成功")
    message: str = Field(..., description="响应消息")
    data: Optional[ExtendedTravelPlan] = Field(None, description="计划数据")
    function_calling_schema: Optional[FunctionCallingSchema] = Field(None, description="Function Calling模式")
    error: Optional[str] = Field(None, description="错误信息")


class PlanUpdateResponse(BaseModel):
    """计划更新响应模型"""
    success: bool = Field(..., description="是否成功")
    updated_fields: List[str] = Field(..., description="更新的字段")
    new_version: int = Field(..., description="新版本号")
    message: str = Field(..., description="响应消息")



