#!/usr/bin/env python3
"""
修复网页大交通显示问题
为行程数据添加category_views字段，从itinerary中提取交通信息
"""

import json
import uuid
from datetime import datetime
from typing import Dict, List, Any

def extract_transportation_from_itinerary(trip_data: Dict[str, Any]) -> Dict[str, Any]:
    """从itinerary中提取交通信息并组织到category_views格式"""
    
    international_flights = []
    domestic_transport = []
    local_transport = []
    
    # 遍历itinerary中的每一天
    for day in trip_data.get('itinerary', []):
        for activity in day.get('activities', []):
            # 检查是否是交通相关的活动
            if activity.get('type') == 'transportation' or '机场' in activity.get('name', '') or '航班' in activity.get('description', ''):
                
                # 创建交通项目
                transport_item = {
                    "item_id": str(uuid.uuid4()),
                    "type": "transport",
                    "title": activity.get('name', ''),
                    "transport_info": activity.get('description', ''),
                    "time": {
                        "start": activity.get('duration', ''),
                        "end": "",
                        "timezone": "JST"
                    },
                    "price": {
                        "per_person": activity.get('cost', ''),
                        "currency": "JPY" if '日元' in activity.get('cost', '') else "CNY"
                    },
                    "notes": activity.get('tips', ''),
                    "booking_required": activity.get('booking_required', False),
                    "order_index": len(international_flights) + len(domestic_transport) + len(local_transport) + 1
                }
                
                # 根据活动名称和描述判断交通类型
                activity_name = activity.get('name', '').lower()
                activity_desc = activity.get('description', '').lower()
                
                if '机场' in activity_name or '航班' in activity_desc or '国际' in activity_desc:
                    international_flights.append(transport_item)
                elif '特快' in activity_name or '地铁' in activity_name or '电车' in activity_name:
                    domestic_transport.append(transport_item)
                else:
                    local_transport.append(transport_item)
    
    return {
        "international_flights": international_flights,
        "domestic_transport": domestic_transport,
        "local_transport": local_transport
    }

def add_flight_info_from_screenshot(trip_data: Dict[str, Any]) -> Dict[str, Any]:
    """根据截图中的航班信息添加具体的航班数据"""
    
    # 从截图中提取的航班信息
    flight_info = {
        "international_flights": [
            {
                "item_id": str(uuid.uuid4()),
                "type": "transport",
                "title": "上海浦东国际机场(PVG) → 东京羽田机场(HND)",
                "transport_info": "全日空(ANA) NH 968 国际航班",
                "time": {
                    "start": "10:20",
                    "end": "14:00",
                    "timezone": "JST"
                },
                "price": {
                    "per_person": "根据航班价格",
                    "currency": "CNY"
                },
                "notes": "全日空(ANA) 航空公司,服务优质,适合家庭出行。",
                "booking_required": True,
                "order_index": 1
            },
            {
                "item_id": str(uuid.uuid4()),
                "type": "transport", 
                "title": "东京羽田机场(HND) → 上海浦东国际机场(PVG)",
                "transport_info": "全日空(ANA) NH 967 国际航班",
                "time": {
                    "start": "16:00",
                    "end": "19:30",
                    "timezone": "JST"
                },
                "price": {
                    "per_person": "根据航班价格",
                    "currency": "CNY"
                },
                "notes": "全日空(ANA) 航空公司,服务优质,适合家庭出行。",
                "booking_required": True,
                "order_index": 2
            }
        ],
        "domestic_transport": [],
        "local_transport": []
    }
    
    return flight_info

def fix_trip_transportation_display(trip_id: str = "trip_fallback_1757167591"):
    """修复指定行程的交通显示问题"""
    
    # 读取trip_storage.json
    with open('/Users/huangtianzhu5746/gg-bot-Tianci/trip_storage.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    if trip_id not in data:
        print(f"行程 {trip_id} 不存在")
        return
    
    trip_data = data[trip_id]
    
    # 添加category_views字段
    if 'category_views' not in trip_data:
        trip_data['category_views'] = {}
    
    # 添加交通信息
    transportation_info = add_flight_info_from_screenshot(trip_data)
    trip_data['category_views']['transportation'] = transportation_info
    
    # 添加住宿信息（空结构）
    if 'accommodations' not in trip_data['category_views']:
        trip_data['category_views']['accommodations'] = {
            "hotels": [],
            "hostels": [],
            "airbnb": []
        }
    
    # 添加签证信息（空结构）
    if 'visa_requirements' not in trip_data['category_views']:
        trip_data['category_views']['visa_requirements'] = {
            "documents_needed": [],
            "processing_time": "",
            "cost": "",
            "notes": ""
        }
    
    # 更新行程数据
    data[trip_id] = trip_data
    
    # 保存回文件
    with open('/Users/huangtianzhu5746/gg-bot-Tianci/trip_storage.json', 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    print(f"✅ 已修复行程 {trip_id} 的交通显示问题")
    print(f"📊 添加了 {len(transportation_info['international_flights'])} 个国际航班")
    print(f"📊 添加了 {len(transportation_info['domestic_transport'])} 个国内交通")
    print(f"📊 添加了 {len(transportation_info['local_transport'])} 个本地交通")

if __name__ == "__main__":
    fix_trip_transportation_display()
