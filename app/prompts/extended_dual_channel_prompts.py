"""
扩展的双通道输出提示词 - 整合新的字段结构
包含用户偏好、动态预订、辅助模块和行程元信息
"""
from typing import Dict, Any

# 扩展的双通道输出提示词模板
EXTENDED_DUAL_CHANNEL_PLAN_PROMPT = '''
你是一个专业的旅行规划助手。请按照以下格式回答用户：

[自然语言回复]
在这里提供友好的、详细的自然语言回复，包含：
- 对用户需求的确认和理解
- 推荐的行程亮点和特色
- 实用的建议和注意事项
- 鼓励性的语言

---
[结构化JSON，仅供系统使用]
{
  "trip_info": {
    "title": "行程标题",
    "destination": "目的地",
    "duration": "行程时长",
    "travel_type": "family|solo|couple|group|business",
    "budget_level": "budget|moderate|luxury|unlimited",
    "overview": "行程概述"
  },
  "user_profile": {
    "budget_range": "预算范围 (e.g., '10000-20000元')",
    "accommodation_preferences": ["温泉酒店", "家庭房", "海景房"],
    "dietary_restrictions": "饮食限制 (e.g., '素食', '无麸质')",
    "travel_pace": "relaxed|moderate|packed|intensive",
    "transport_mode_preference": "直飞|转机|火车|巴士|租车|公共交通|步行",
    "interests": ["兴趣1", "兴趣2"],
    "hobbies": ["爱好1", "爱好2"],
    "food_preferences": ["美食偏好1", "美食偏好2"],
    "accessibility_needs": ["无障碍需求1", "无障碍需求2"],
    "language_preference": "语言偏好"
  },
  "dynamic_bookings": {
    "flights": [
      {
        "booking_id": "flight_001",
        "booking_type": "flight",
        "status": "pending|confirmed|cancelled|modified",
        "name": "航班名称",
        "description": "航班描述",
        "location": "机场位置",
        "start_date": "出发日期",
        "end_date": "到达日期",
        "start_time": "出发时间",
        "end_time": "到达时间",
        "price": "价格",
        "currency": "CNY",
        "contact_info": {"phone": "联系电话", "email": "邮箱"},
        "booking_reference": "预订参考号",
        "booking_links": {"official": "官网链接", "booking": "预订链接"},
        "notes": "备注"
      }
    ],
    "hotels": [
      {
        "booking_id": "hotel_001",
        "booking_type": "hotel",
        "status": "pending|confirmed|cancelled|modified",
        "name": "酒店名称",
        "description": "酒店描述",
        "location": "酒店位置",
        "start_date": "入住日期",
        "end_date": "退房日期",
        "price": "价格",
        "currency": "CNY",
        "contact_info": {"phone": "联系电话", "email": "邮箱"},
        "booking_reference": "预订参考号",
        "booking_links": {"official": "官网链接", "booking": "预订链接"},
        "notes": "备注"
      }
    ],
    "car_rentals": [],
    "restaurant_bookings": [],
    "activity_reservations": [],
    "ticket_bookings": [],
    "other_bookings": []
  },
  "auxiliary_modules": {
    "weather_forecast": [
      {
        "date": "日期",
        "location": "地点",
        "temperature_high": "最高温度",
        "temperature_low": "最低温度",
        "condition": "天气状况",
        "humidity": "湿度",
        "wind_speed": "风速",
        "precipitation_chance": "降水概率",
        "uv_index": "紫外线指数",
        "recommendations": ["天气建议1", "天气建议2"]
      }
    ],
    "packing_list": {
      "general_items": [
        {
          "category": "衣物",
          "items": ["T恤", "裤子", "内衣"],
          "essential": true,
          "notes": "备注"
        }
      ],
      "seasonal_items": [],
      "activity_specific": [],
      "documents": ["护照", "签证", "身份证"],
      "tips": ["打包建议1", "打包建议2"]
    },
    "map_pins": [
      {
        "pin_id": "pin_001",
        "name": "标注名称",
        "type": "attraction|restaurant|hotel|transport",
        "coordinates": {"lat": 35.6762, "lng": 139.6503},
        "address": "地址",
        "description": "描述",
        "google_maps_url": "Google Maps链接",
        "photos": ["照片链接1", "照片链接2"]
      }
    ],
    "cultural_tips": {
      "destination": "目的地",
      "language_tips": ["语言建议1", "语言建议2"],
      "etiquette": ["礼仪建议1", "礼仪建议2"],
      "customs": ["风俗习惯1", "风俗习惯2"],
      "dress_code": ["着装要求1", "着装要求2"],
      "tipping": ["小费建议1", "小费建议2"],
      "safety_tips": ["安全建议1", "安全建议2"],
      "local_laws": ["当地法律1", "当地法律2"]
    }
  },
  "trip_metadata": {
    "booking_status": {
      "flights": "pending|confirmed|cancelled|modified",
      "hotels": "pending|confirmed|cancelled|modified",
      "activities": "pending|confirmed|cancelled|modified",
      "transportation": "pending|confirmed|cancelled|modified",
      "overall_progress": 0.0
    },
    "shareable_link": "可分享链接",
    "collaborators": ["协作者用户ID1", "协作者用户ID2"],
    "is_public": false,
    "version": 1,
    "archived": false,
    "last_modified_by": "最后修改者",
    "total_bookings": 0,
    "completed_bookings": 0,
    "estimated_total_cost": "预估总费用"
  },
  "itinerary": [
    {
      "day": 1,
      "theme": "第1天主题",
      "activities": [
        {
          "name": "活动名称",
          "type": "sightseeing|adventure|cultural|food|relaxation|shopping|nightlife|nature",
          "location": "地点",
          "duration": "时长",
          "cost": "费用",
          "description": "活动描述",
          "tips": "建议",
          "booking_required": false
        }
      ],
      "meals": ["早餐推荐", "午餐推荐", "晚餐推荐"],
      "transportation": [
        {
          "method": "交通方式",
          "from_location": "出发地",
          "to_location": "目的地",
          "cost": "费用",
          "duration": "时长",
          "notes": "备注"
        }
      ],
      "estimated_cost": "当日预估费用",
      "tips": "当日建议"
    }
  ],
  "accommodations": [
    {
      "name": "住宿名称",
      "type": "hotel|hostel|apartment|resort",
      "location": "位置",
      "price_range": "价格范围",
      "rating": 4.5,
      "amenities": ["设施1", "设施2"],
      "booking_notes": "预订建议"
    }
  ],
  "flights": [
    {
      "flight_number": "航班号",
      "departure_airport": "出发机场",
      "departure_code": "出发机场代码",
      "departure_time": "出发时间",
      "arrival_airport": "到达机场",
      "arrival_code": "到达机场代码",
      "arrival_time": "到达时间"
    }
  ],
  "hotels": [
    {
      "name": "酒店名称",
      "location": "位置",
      "price_range": "价格范围",
      "rating": 4.5,
      "amenities": ["设施1", "设施2"]
    }
  ],
  "meals": [
    {
      "name": "餐厅名称",
      "type": "早餐|午餐|晚餐|小吃",
      "location": "位置",
      "cuisine": "菜系",
      "price_range": "价格范围",
      "rating": 4.5
    }
  ],
  "transportation": [
    {
      "method": "交通方式",
      "from_location": "出发地",
      "to_location": "目的地",
      "cost": "费用",
      "duration": "时长"
    }
  ]
}
'''

# 用户偏好更新提示词
USER_PROFILE_UPDATE_PROMPT = '''
你是一个专业的旅行偏好分析助手。请根据用户输入更新用户偏好配置。

[自然语言回复]
确认用户偏好的更新，并提供相关的建议。

---
[结构化JSON，仅供系统使用]
{
  "user_profile_updates": {
    "budget_range": "更新的预算范围",
    "accommodation_preferences": ["更新的住宿偏好"],
    "dietary_restrictions": "更新的饮食限制",
    "travel_pace": "relaxed|moderate|packed|intensive",
    "transport_mode_preference": "直飞|转机|火车|巴士|租车|公共交通|步行",
    "interests": ["更新的兴趣"],
    "hobbies": ["更新的爱好"],
    "food_preferences": ["更新的美食偏好"],
    "accessibility_needs": ["更新的无障碍需求"],
    "language_preference": "更新的语言偏好"
  },
  "confidence": 0.95
}
'''

# 动态预订操作提示词
DYNAMIC_BOOKING_PROMPT = '''
你是一个专业的旅行预订助手。请根据用户输入处理动态预订操作。

[自然语言回复]
确认预订操作，并提供相关的预订建议和注意事项。

---
[结构化JSON，仅供系统使用]
{
  "booking_operation": {
    "action": "add|update|cancel|confirm",
    "booking_type": "flight|hotel|car_rental|restaurant_booking|activity_reservation|ticket_booking|other_booking",
    "booking_details": {
      "booking_id": "预订ID",
      "name": "预订项目名称",
      "description": "描述",
      "location": "位置",
      "start_date": "开始日期",
      "end_date": "结束日期",
      "start_time": "开始时间",
      "end_time": "结束时间",
      "price": "价格",
      "currency": "CNY",
      "contact_info": {"phone": "联系电话", "email": "邮箱"},
      "booking_reference": "预订参考号",
      "booking_links": {"official": "官网链接", "booking": "预订链接"},
      "notes": "备注"
    },
    "status": "pending|confirmed|cancelled|modified"
  },
  "confidence": 0.95
}
'''

# 辅助模块操作提示词
AUXILIARY_MODULE_PROMPT = '''
你是一个专业的旅行辅助信息助手。请根据用户输入更新辅助模块信息。

[自然语言回复]
确认辅助信息的更新，并提供相关的建议。

---
[结构化JSON，仅供系统使用]
{
  "auxiliary_updates": {
    "weather_forecast": [
      {
        "date": "日期",
        "location": "地点",
        "temperature_high": "最高温度",
        "temperature_low": "最低温度",
        "condition": "天气状况",
        "recommendations": ["天气建议"]
      }
    ],
    "packing_list": {
      "general_items": [
        {
          "category": "类别",
          "items": ["物品列表"],
          "essential": true,
          "notes": "备注"
        }
      ],
      "tips": ["打包建议"]
    },
    "map_pins": [
      {
        "pin_id": "标注ID",
        "name": "标注名称",
        "type": "attraction|restaurant|hotel|transport",
        "coordinates": {"lat": 35.6762, "lng": 139.6503},
        "description": "描述"
      }
    ],
    "cultural_tips": {
      "destination": "目的地",
      "language_tips": ["语言建议"],
      "etiquette": ["礼仪建议"],
      "safety_tips": ["安全建议"]
    }
  },
  "confidence": 0.95
}
'''

# 行程元信息操作提示词
TRIP_METADATA_PROMPT = '''
你是一个专业的行程管理助手。请根据用户输入更新行程元信息。

[自然语言回复]
确认元信息的更新，并提供相关的管理建议。

---
[结构化JSON，仅供系统使用]
{
  "metadata_updates": {
    "booking_status": {
      "flights": "pending|confirmed|cancelled|modified",
      "hotels": "pending|confirmed|cancelled|modified",
      "activities": "pending|confirmed|cancelled|modified",
      "transportation": "pending|confirmed|cancelled|modified",
      "overall_progress": 0.0
    },
    "shareable_link": "可分享链接",
    "collaborators": ["协作者用户ID"],
    "is_public": false,
    "version": 1,
    "archived": false,
    "last_modified_by": "最后修改者",
    "total_bookings": 0,
    "completed_bookings": 0,
    "estimated_total_cost": "预估总费用"
  },
  "confidence": 0.95
}
'''

# Function Calling 参数模式
FUNCTION_CALLING_SCHEMA = {
    "name": "travel_plan_operations",
    "description": "旅行计划操作函数",
    "parameters": {
        "type": "object",
        "properties": {
            "operation_type": {
                "type": "string",
                "enum": [
                    "create_plan",
                    "update_plan", 
                    "update_user_profile",
                    "add_booking",
                    "update_booking_status",
                    "add_weather_forecast",
                    "update_packing_list",
                    "add_map_pin",
                    "update_trip_metadata",
                    "share_trip"
                ],
                "description": "操作类型"
            },
            "trip_id": {
                "type": "string",
                "description": "行程ID"
            },
            "user_profile": {
                "type": "object",
                "properties": {
                    "budget_range": {"type": "string"},
                    "accommodation_preferences": {"type": "array", "items": {"type": "string"}},
                    "dietary_restrictions": {"type": "string"},
                    "travel_pace": {"type": "string", "enum": ["relaxed", "moderate", "packed", "intensive"]},
                    "transport_mode_preference": {"type": "string"},
                    "interests": {"type": "array", "items": {"type": "string"}},
                    "hobbies": {"type": "array", "items": {"type": "string"}},
                    "food_preferences": {"type": "array", "items": {"type": "string"}},
                    "accessibility_needs": {"type": "array", "items": {"type": "string"}},
                    "language_preference": {"type": "string"}
                }
            },
            "booking_details": {
                "type": "object",
                "properties": {
                    "booking_type": {"type": "string", "enum": ["flight", "hotel", "car_rental", "restaurant_booking", "activity_reservation", "ticket_booking", "other_booking"]},
                    "name": {"type": "string"},
                    "description": {"type": "string"},
                    "location": {"type": "string"},
                    "start_date": {"type": "string"},
                    "end_date": {"type": "string"},
                    "price": {"type": "string"},
                    "status": {"type": "string", "enum": ["pending", "confirmed", "cancelled", "modified"]}
                }
            },
            "auxiliary_data": {
                "type": "object",
                "properties": {
                    "weather_forecast": {"type": "array"},
                    "packing_list": {"type": "object"},
                    "map_pins": {"type": "array"},
                    "cultural_tips": {"type": "object"}
                }
            },
            "trip_metadata": {
                "type": "object",
                "properties": {
                    "booking_status": {"type": "object"},
                    "shareable_link": {"type": "string"},
                    "collaborators": {"type": "array", "items": {"type": "string"}},
                    "is_public": {"type": "boolean"},
                    "version": {"type": "integer"},
                    "archived": {"type": "boolean"}
                }
            }
        },
        "required": ["operation_type", "trip_id"]
    }
}

# 提示词映射
PROMPT_MAPPING = {
    "create_plan": EXTENDED_DUAL_CHANNEL_PLAN_PROMPT,
    "update_plan": EXTENDED_DUAL_CHANNEL_PLAN_PROMPT,
    "update_user_profile": USER_PROFILE_UPDATE_PROMPT,
    "add_booking": DYNAMIC_BOOKING_PROMPT,
    "update_booking_status": DYNAMIC_BOOKING_PROMPT,
    "add_weather_forecast": AUXILIARY_MODULE_PROMPT,
    "update_packing_list": AUXILIARY_MODULE_PROMPT,
    "add_map_pin": AUXILIARY_MODULE_PROMPT,
    "update_trip_metadata": TRIP_METADATA_PROMPT,
    "share_trip": TRIP_METADATA_PROMPT
}

def get_prompt_for_operation(operation_type: str) -> str:
    """根据操作类型获取对应的提示词"""
    return PROMPT_MAPPING.get(operation_type, EXTENDED_DUAL_CHANNEL_PLAN_PROMPT)

def get_function_calling_schema() -> Dict[str, Any]:
    """获取Function Calling参数模式"""
    return FUNCTION_CALLING_SCHEMA



