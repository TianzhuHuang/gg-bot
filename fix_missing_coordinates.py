#!/usr/bin/env python3
"""
修复缺失的坐标数据
为没有坐标的地点添加坐标信息
"""

import json
import uuid
from typing import Dict, Any

# 地点坐标映射
LOCATION_COORDINATES = {
    "千叶县浦安市": {"lat": 35.6361, "lng": 139.8883},  # 东京迪士尼乐园
    "港区台场": {"lat": 35.6300, "lng": 139.7800},      # 台场
    "港区": {"lat": 35.6581, "lng": 139.7516},          # 东京塔
    "千代田区": {"lat": 35.6981, "lng": 139.7731},      # 秋叶原
    "台东区浅草": {"lat": 35.7148, "lng": 139.7967},    # 浅草寺
    "东京羽田机场（HND）": {"lat": 35.6762, "lng": 139.6503},  # 羽田机场
}

def fix_missing_coordinates(trip_id: str = "trip_fallback_1757167591"):
    """修复指定行程的缺失坐标"""
    
    # 读取trip_storage.json
    with open('/Users/huangtianzhu5746/gg-bot-Tianci/trip_storage.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    if trip_id not in data:
        print(f"行程 {trip_id} 不存在")
        return
    
    trip_data = data[trip_id]
    fixed_count = 0
    
    # 修复itinerary中的坐标
    if 'itinerary' in trip_data:
        for day in trip_data['itinerary']:
            for activity in day.get('activities', []):
                location = activity.get('location', '')
                if location in LOCATION_COORDINATES:
                    # 这里我们只是记录需要修复的地点
                    # 实际的坐标修复会在enhanced_converter中处理
                    print(f"📍 需要修复坐标的地点: {location}")
                    fixed_count += 1
    
    print(f"✅ 发现 {fixed_count} 个需要修复坐标的地点")
    
    # 保存数据
    with open('/Users/huangtianzhu5746/gg-bot-Tianci/trip_storage.json', 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    return LOCATION_COORDINATES

def update_enhanced_converter_with_coordinates():
    """更新enhanced_converter以包含坐标修复逻辑"""
    
    coordinates_map = fix_missing_coordinates()
    
    # 读取enhanced_converter.py
    with open('/Users/huangtianzhu5746/gg-bot-Tianci/app/services/enhanced_converter.py', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 在_convert_activity_to_item方法中添加坐标修复逻辑
    coordinate_fix_code = '''
    # Fix missing coordinates
    if location_info and not location_info.coordinates:
        location_name = location_info.name
        if location_name in LOCATION_COORDINATES:
            coords = LOCATION_COORDINATES[location_name]
            location_info.coordinates = coords
            logger.info(f"Fixed coordinates for {location_name}: {coords}")
    '''
    
    # 在文件开头添加坐标映射
    coordinate_map_code = f'''
# Location coordinates mapping for missing data
LOCATION_COORDINATES = {json.dumps(coordinates_map, ensure_ascii=False, indent=4)}
'''
    
    # 在imports后添加坐标映射
    if "LOCATION_COORDINATES" not in content:
        # 找到imports结束的位置
        import_end = content.find("logger = logging.getLogger(__name__)")
        if import_end != -1:
            insert_pos = content.find("\n", import_end) + 1
            content = content[:insert_pos] + coordinate_map_code + content[insert_pos:]
    
    # 在_convert_activity_to_item方法中添加坐标修复
    if "Fix missing coordinates" not in content:
        # 找到location_info创建的位置
        location_pos = content.find("location_info = LocationInfo(")
        if location_pos != -1:
            # 找到LocationInfo创建的结束位置
            end_pos = content.find(")", location_pos)
            if end_pos != -1:
                end_pos = content.find("\n", end_pos) + 1
                content = content[:end_pos] + coordinate_fix_code + content[end_pos:]
    
    # 保存修改后的文件
    with open('/Users/huangtianzhu5746/gg-bot-Tianci/app/services/enhanced_converter.py', 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("✅ 已更新enhanced_converter.py以包含坐标修复逻辑")

if __name__ == "__main__":
    update_enhanced_converter_with_coordinates()
