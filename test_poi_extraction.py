#!/usr/bin/env python3
"""
测试POI提取功能的脚本
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.utils.json_parser import JSONParser

def test_poi_extraction():
    """测试POI提取功能"""
    print("🧪 测试POI提取功能...")
    
    # 模拟bot的自然语言回复（包含迪士尼和涩谷信息）
    sample_response = """
    没问题!在第2天的行程中加入涩谷是个很好的主意,涩谷是东京非常热闹和时尚的地区,适合家庭游玩!以下是更新后的行程安排:

    ###更新后的第2天行程:东京游玩与涩谷探访
    
    第2天:东京游玩与涩谷探访
    
    上午：
    前往东京迪士尼乐园,这是孩子们最期待的地方。确保提前在线购买门票,票价约为600元/人,孩子的票价可能会稍低。
    游玩时间为整天,可以尽情享受各种游乐设施和表演。
    
    中午：
    在迪士尼乐园内享用午餐,建议选择乐园内的人气餐厅,预算约为100-200元/人。
    
    下午：
    从迪士尼乐园返回东京后,前往涩谷(可以乘坐JR或地铁,约30分钟)。
    在涩谷,可以逛涩谷109购物中心,体验年轻时尚的氛围。
    不要错过涩谷十字路口,这是世界上最繁忙的交叉路口,适合拍照留念。
    
    晚上：
    在涩谷附近享用晚餐,推荐尝试当地的居酒屋或拉面店,预算约为200-500元/人。
    如果时间允许,可以在涩谷享受夜景,感受东京的夜生活。
    """
    
    # 测试JSON解析器的fallback功能
    print("📝 测试JSON解析器fallback功能...")
    
    # 模拟一个失败的JSON解析
    failed_json = """
    {
      "id": "trip_123",
      "title": "东京、箱根与河口湖家庭之旅",
      "destination": "东京、箱根、河口湖",
      "duration": "5天",
      "travel_type": "family",
      "budget_level": "moderate",
      "overview": "为一家三口设计的5天旅行行程",
      "itinerary": [
        {
          "day": 1,
          "theme": "抵达东京",
          "activities": [
            {
              "name": "抵达东京活动",
              "type": "sightseeing",
              "location": "东京、箱根、河口湖",
              "duration": "全天",
              "cost": "待定",
              "description": "抵达东京的详细安排",
              "tips": "请查看完整行程详情",
              "booking_required": false
            }
          ]
        }
      ]
    """
    
    # 测试解析
    result = JSONParser.parse(failed_json)
    
    if result:
        print("✅ JSON解析成功")
        print(f"📋 标题: {result.get('title')}")
        print(f"🗺️ 目的地: {result.get('destination')}")
        print(f"📅 天数: {result.get('duration')}")
        
        # 检查行程
        itinerary = result.get('itinerary', [])
        print(f"📝 行程天数: {len(itinerary)}")
        
        for day in itinerary:
            day_num = day.get('day')
            theme = day.get('theme')
            activities = day.get('activities', [])
            
            print(f"\n第{day_num}天: {theme}")
            print(f"  活动数量: {len(activities)}")
            
            for activity in activities:
                name = activity.get('name')
                location = activity.get('location')
                activity_type = activity.get('type')
                cost = activity.get('cost')
                
                print(f"    - {name} ({activity_type})")
                print(f"      位置: {location}")
                print(f"      费用: {cost}")
                
                # 检查是否包含具体的POI信息
                if '迪士尼' in name or '涩谷' in name or '109' in name:
                    print(f"      ✅ 包含具体POI信息!")
                else:
                    print(f"      ❌ 缺少具体POI信息")
    else:
        print("❌ JSON解析失败")
    
    # 测试fallback功能
    print("\n🔄 测试fallback功能...")
    fallback_result = JSONParser._create_fallback_plan(sample_response)
    
    if fallback_result:
        print("✅ Fallback功能正常")
        
        # 检查是否提取到了具体的POI
        itinerary = fallback_result.get('itinerary', [])
        for day in itinerary:
            if day.get('day') == 2:
                activities = day.get('activities', [])
                print(f"\n第2天活动:")
                for activity in activities:
                    name = activity.get('name')
                    if '迪士尼' in name or '涩谷' in name or '109' in name:
                        print(f"  ✅ {name} - 成功提取具体POI!")
                    else:
                        print(f"  ❌ {name} - 通用描述")
    
    print("\n🎯 测试完成!")

if __name__ == "__main__":
    test_poi_extraction()




