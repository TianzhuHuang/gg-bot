#!/usr/bin/env python3
"""
测试地理编码服务修复的脚本
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.geocoding_service import GeocodingService

async def test_geocoding_service():
    """测试地理编码服务"""
    print("🧪 测试地理编码服务...")
    
    service = GeocodingService()
    
    # 测试POI坐标获取
    test_locations = [
        "東京迪士尼樂園",
        "千葉縣浦安市舞浜1-1", 
        "澀谷109購物中心",
        "澀谷區道玄坂2-29-1",
        "澀谷十字路口",
        "淺草寺",
        "台東區淺草2-3-1",
        "淺草區"
    ]
    
    print("\n📍 测试POI坐标获取:")
    for location in test_locations:
        coords = await service.get_coordinates(location)
        if coords:
            print(f"  ✅ {location}: {coords}")
        else:
            print(f"  ❌ {location}: 未找到坐标")
    
    # 测试模式匹配
    print("\n🔍 测试模式匹配:")
    test_patterns = [
        "迪士尼樂園",
        "舞浜",
        "澀谷109",
        "十字路口",
        "淺草",
        "台東區"
    ]
    
    for pattern in test_patterns:
        coords = service._extract_coordinates_from_name(pattern)
        if coords:
            print(f"  ✅ {pattern}: {coords}")
        else:
            print(f"  ❌ {pattern}: 未找到坐标")
    
    print("\n🎯 测试完成!")

if __name__ == "__main__":
    import asyncio
    asyncio.run(test_geocoding_service())
