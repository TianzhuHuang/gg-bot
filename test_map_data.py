#!/usr/bin/env python3
"""
测试地图数据生成的脚本
"""
import sys
import os
import json
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.geocoding_service import GeocodingService
from app.services.file_storage import FileStorage

async def test_map_data():
    """测试地图数据生成"""
    print("🧪 测试地图数据生成...")
    
    # 读取行程数据
    storage = FileStorage()
    plan = storage.get_plan("trip_7538294547_1757169190")
    
    if not plan:
        print("❌ 未找到行程数据")
        return
    
    print(f"📋 行程标题: {plan.title}")
    print(f"🗺️ 目的地: {plan.destination}")
    
    # 测试地理编码服务
    geocoding = GeocodingService()
    
    print("\n📍 测试POI坐标获取:")
    poi_coords = []
    
    for day in plan.itinerary:
        print(f"\n第{day.day}天: {day.theme}")
        
        # 处理活动
        if hasattr(day, 'activities') and day.activities:
            for activity in day.activities:
                location = activity.location
                coords = await geocoding.get_coordinates(location)
                if coords:
                    poi_coords.append({
                        "name": activity.name,
                        "location": location,
                        "coords": coords,
                        "day": day.day
                    })
                    print(f"  ✅ {activity.name}: {location} -> {coords}")
                else:
                    print(f"  ❌ {activity.name}: {location} -> 未找到坐标")
        
        # 处理餐食
        if hasattr(day, 'meals') and day.meals:
            for meal in day.meals:
                if isinstance(meal, str):
                    meal_name = meal
                    meal_location = "附近餐厅"
                else:
                    meal_name = meal.get('name', '用餐')
                    meal_location = meal.get('location', '附近餐厅')
                
                coords = await geocoding.get_coordinates(meal_location)
                if coords:
                    poi_coords.append({
                        "name": meal_name,
                        "location": meal_location,
                        "coords": coords,
                        "day": day.day,
                        "type": "meal"
                    })
                    print(f"  🍽️ {meal_name}: {meal_location} -> {coords}")
                else:
                    print(f"  ❌ {meal_name}: {meal_location} -> 未找到坐标")
    
    print(f"\n📊 总结:")
    print(f"  总POI数量: {len(poi_coords)}")
    
    # 按天分组
    day_groups = {}
    for poi in poi_coords:
        day = poi['day']
        if day not in day_groups:
            day_groups[day] = []
        day_groups[day].append(poi)
    
    for day, pois in day_groups.items():
        print(f"  第{day}天: {len(pois)}个POI")
        for poi in pois:
            print(f"    - {poi['name']} ({poi['coords']})")
    
    print("\n🎯 测试完成!")

if __name__ == "__main__":
    import asyncio
    asyncio.run(test_map_data())




