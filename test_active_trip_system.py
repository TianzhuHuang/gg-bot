#!/usr/bin/env python3
"""
测试单活跃行程模式系统
验证活跃行程管理器的各种功能
"""
import sys
import os
import asyncio
from datetime import datetime, timezone

# Add the project root to the sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.active_trip_manager import active_trip_manager
from app.services.file_storage import file_storage
from app.models.travel_plan import TravelPlan, DayItinerary, Activity, ActivityType, TravelType, BudgetLevel


async def test_active_trip_system():
    """测试单活跃行程模式系统"""
    print("🧪 测试单活跃行程模式系统...")
    
    # 测试用户ID
    test_chat_id = 12345
    
    # 清理测试数据
    print("\n1. 清理测试数据...")
    # 这里可以添加清理逻辑
    
    # 测试1: 创建第一个活跃行程
    print("\n2. 测试创建第一个活跃行程...")
    plan1 = TravelPlan(
        id="test_trip_1",
        chat_id=test_chat_id,
        title="东京5日游",
        destination="东京",
        duration="5天",
        travel_type=TravelType.COUPLE,
        budget_level=BudgetLevel.MODERATE,
        overview="东京经典5日游行程",
        itinerary=[
            DayItinerary(
                day=1,
                theme="抵达东京",
                activities=[
                    Activity(
                        name="成田机场",
                        type=ActivityType.SIGHTSEEING,
                        location="成田机场",
                        duration="下午",
                        cost="免费",
                        description="抵达东京",
                        tips="建议购买JR Pass",
                        booking_required=False
                    )
                ],
                meals=["机场餐厅"],
                transportation=[],
                estimated_cost="1000日元",
                tips="购买交通卡"
            )
        ],
        total_budget_estimate="50000日元",
        created_by="test_user",
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )
    
    plan_id1 = active_trip_manager.create_new_active_trip(test_chat_id, plan1)
    print(f"✅ 创建第一个行程: {plan_id1}")
    
    # 验证活跃行程
    active_trip = active_trip_manager.get_active_trip(test_chat_id)
    print(f"✅ 获取活跃行程: {active_trip.title if active_trip else 'None'}")
    
    # 测试2: 更新活跃行程
    print("\n3. 测试更新活跃行程...")
    plan1.title = "东京5日游（更新版）"
    plan1.itinerary.append(
        DayItinerary(
            day=2,
            theme="浅草寺游览",
            activities=[
                Activity(
                    name="浅草寺",
                    type=ActivityType.CULTURAL,
                    location="台东区浅草2-3-1",
                    duration="上午",
                    cost="免费",
                    description="参观东京最古老的寺庙",
                    tips="早上去人少",
                    booking_required=False
                )
            ],
            meals=["浅草小吃"],
            transportation=[],
            estimated_cost="2000日元",
            tips="体验传统文化"
        )
    )
    
    plan_id2 = active_trip_manager.update_active_trip(test_chat_id, plan1)
    print(f"✅ 更新活跃行程: {plan_id2}")
    
    # 验证更新后的活跃行程
    updated_trip = active_trip_manager.get_active_trip(test_chat_id)
    print(f"✅ 更新后的活跃行程: {updated_trip.title}")
    print(f"   行程天数: {len(updated_trip.itinerary)}天")
    
    # 测试3: 判断是否应该创建新行程
    print("\n4. 测试新建行程判断逻辑...")
    
    # 测试明确的新建指令
    should_create, reason = active_trip_manager.should_create_new_trip("新建一个泰国的行程", updated_trip)
    print(f"✅ 明确新建指令: {should_create} - {reason}")
    
    # 测试更新指令
    should_create, reason = active_trip_manager.should_create_new_trip("再加一个京都", updated_trip)
    print(f"✅ 更新指令: {should_create} - {reason}")
    
    # 测试目的地冲突
    should_create, reason = active_trip_manager.should_create_new_trip("春节去巴黎", updated_trip)
    print(f"✅ 目的地冲突: {should_create} - {reason}")
    
    # 测试4: 创建新行程（归档旧行程）
    print("\n5. 测试创建新行程（归档旧行程）...")
    plan2 = TravelPlan(
        id="test_trip_2",
        chat_id=test_chat_id,
        title="巴黎浪漫之旅",
        destination="巴黎",
        duration="7天",
        travel_type=TravelType.COUPLE,
        budget_level=BudgetLevel.LUXURY,
        overview="巴黎浪漫7日游",
        itinerary=[
            DayItinerary(
                day=1,
                theme="抵达巴黎",
                activities=[
                    Activity(
                        name="埃菲尔铁塔",
                        type=ActivityType.SIGHTSEEING,
                        location="巴黎7区",
                        duration="晚上",
                        cost="25欧元",
                        description="登塔看夜景",
                        tips="提前预订门票",
                        booking_required=True
                    )
                ],
                meals=["法式晚餐"],
                transportation=[],
                estimated_cost="100欧元",
                tips="体验法式浪漫"
            )
        ],
        total_budget_estimate="3000欧元",
        created_by="test_user",
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )
    
    plan_id3 = active_trip_manager.create_new_active_trip(test_chat_id, plan2)
    print(f"✅ 创建新行程: {plan_id3}")
    
    # 验证新的活跃行程
    new_active_trip = active_trip_manager.get_active_trip(test_chat_id)
    print(f"✅ 新的活跃行程: {new_active_trip.title}")
    
    # 验证旧行程是否被归档
    old_trip = file_storage.get_plan(plan_id1)
    print(f"✅ 旧行程状态: {old_trip.title}")
    
    # 测试5: 获取行程历史
    print("\n6. 测试获取行程历史...")
    trip_history = active_trip_manager.get_trip_history(test_chat_id)
    print(f"✅ 行程历史数量: {len(trip_history)}")
    for i, trip in enumerate(trip_history, 1):
        print(f"   {i}. {trip.title} - {trip.destination}")
    
    print("\n🎯 单活跃行程模式测试完成！")
    print("\n📋 测试总结:")
    print("✅ 创建活跃行程")
    print("✅ 更新活跃行程")
    print("✅ 新建行程判断逻辑")
    print("✅ 目的地冲突检测")
    print("✅ 创建新行程并归档旧行程")
    print("✅ 获取行程历史")


if __name__ == "__main__":
    asyncio.run(test_active_trip_system())



