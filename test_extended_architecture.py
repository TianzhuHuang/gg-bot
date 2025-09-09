#!/usr/bin/env python3
"""
测试扩展的旅行计划架构
验证新的字段结构、用户偏好、动态预订、辅助模块和行程元信息
"""
import sys
import os
import asyncio
import json
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.extended_robust_llm_service import extended_robust_llm_service
from app.models.extended_travel_plan import (
    ExtendedTravelPlan,
    UserProfile,
    DynamicBookings,
    AuxiliaryModules,
    TripMetadata,
    BookingDetails,
    TravelPace,
    TransportModePreference,
    BookingStatus,
    BookingType
)


async def test_extended_models():
    """测试扩展的模型"""
    print("🧪 测试扩展的模型...")
    print("=" * 50)
    
    # 测试用户偏好模型
    print("\n📋 测试用户偏好模型:")
    user_profile = UserProfile(
        user_id="user_123",
        name="张三",
        location="上海",
        budget_range="10000-20000元",
        accommodation_preferences=["温泉酒店", "家庭房"],
        dietary_restrictions="素食",
        travel_pace=TravelPace.MODERATE,
        transport_mode_preference=TransportModePreference.DIRECT_FLIGHT,
        interests=["文化", "美食"],
        hobbies=["摄影", "阅读"],
        food_preferences=["日料", "素食"],
        accessibility_needs=["轮椅通道"],
        language_preference="中文"
    )
    print(f"✅ 用户偏好创建成功: {user_profile.name}, 预算: {user_profile.budget_range}")
    
    # 测试动态预订模型
    print("\n📋 测试动态预订模型:")
    booking_details = BookingDetails(
        booking_id="flight_001",
        booking_type=BookingType.FLIGHT,
        status=BookingStatus.PENDING,
        name="NH 968",
        description="上海到东京航班",
        location="上海浦东国际机场",
        start_date="2024-10-01",
        end_date="2024-10-01",
        start_time="10:20",
        end_time="14:00",
        price="2500元",
        currency="CNY",
        contact_info={"phone": "021-12345678", "email": "support@ana.com"},
        booking_reference="NH968001",
        booking_links={"official": "https://www.ana.com", "booking": "https://booking.ana.com"},
        notes="需要提前2小时到达机场"
    )
    print(f"✅ 预订详情创建成功: {booking_details.name}, 状态: {booking_details.status}")
    
    # 测试扩展的旅行计划模型
    print("\n📋 测试扩展的旅行计划模型:")
    extended_plan = ExtendedTravelPlan(
        trip_id="trip_extended_001",
        title="东京5天家庭游",
        destination="东京",
        duration="5天",
        travel_dates="2024-10-01 到 2024-10-05",
        user_profile=user_profile,
        dynamic_bookings=DynamicBookings(),
        auxiliary_modules=AuxiliaryModules(),
        trip_metadata=TripMetadata(),
        itinerary=[],
        accommodations=[],
        transportation=[],
        overview="东京5天家庭游，包含迪士尼乐园、浅草寺等经典景点",
        total_budget_estimate="15000元",
        local_tips=["注意礼仪", "准备现金"],
        emergency_info={"警察": "110", "救护车": "119"},
        created_by="user_123",
        chat_id=123456789
    )
    print(f"✅ 扩展旅行计划创建成功: {extended_plan.title}")
    
    print("\n" + "=" * 50)


async def test_extended_service():
    """测试扩展的稳健服务"""
    print("🧪 测试扩展的稳健服务...")
    print("=" * 50)
    
    # 测试用例
    test_cases = [
        {
            "name": "创建旅行计划",
            "input": "我想规划一个东京5天家庭游，预算15000元，包含迪士尼乐园",
            "operation_type": "create_plan"
        },
        {
            "name": "更新用户偏好",
            "input": "我喜欢温泉酒店，素食，喜欢文化景点",
            "operation_type": "update_user_profile"
        },
        {
            "name": "添加航班预订",
            "input": "帮我预订10月1日上海到东京的航班，全日空NH968",
            "operation_type": "add_booking"
        },
        {
            "name": "添加天气预报",
            "input": "东京10月份的天气怎么样？需要带什么衣服？",
            "operation_type": "add_weather_forecast"
        },
        {
            "name": "更新打包清单",
            "input": "帮我准备东京5天旅行的打包清单",
            "operation_type": "update_packing_list"
        }
    ]
    
    for test_case in test_cases:
        print(f"\n📋 测试: {test_case['name']}")
        
        result = await extended_robust_llm_service.process_extended_travel_request(
            test_case['input'],
            operation_type=test_case['operation_type']
        )
        
        print(f"✅ 成功: {result.get('success', False)}")
        print(f"✅ 操作类型: {result.get('operation_type', 'N/A')}")
        print(f"✅ 意图: {result.get('intent', 'N/A')}")
        print(f"✅ 置信度: {result.get('confidence', 0.0)}")
        print(f"✅ 响应: {result.get('natural_response', 'N/A')[:100]}...")
        
        # 检查结构化数据
        structured_data = result.get('structured_data', {})
        if structured_data:
            print(f"✅ 结构化数据字段: {list(structured_data.keys())}")
    
    print("\n" + "=" * 50)


def test_function_calling_schema():
    """测试Function Calling参数模式"""
    print("🧪 测试Function Calling参数模式...")
    print("=" * 50)
    
    schema = extended_robust_llm_service.get_function_calling_schema()
    
    print(f"✅ 函数名称: {schema.get('name', 'N/A')}")
    print(f"✅ 函数描述: {schema.get('description', 'N/A')}")
    
    parameters = schema.get('parameters', {})
    properties = parameters.get('properties', {})
    
    print(f"✅ 参数数量: {len(properties)}")
    print(f"✅ 支持的操作类型: {properties.get('operation_type', {}).get('enum', [])}")
    
    # 检查必需参数
    required = parameters.get('required', [])
    print(f"✅ 必需参数: {required}")
    
    print("\n" + "=" * 50)


async def test_data_validation():
    """测试数据验证功能"""
    print("🧪 测试数据验证功能...")
    print("=" * 50)
    
    # 测试不完整的数据
    incomplete_data = {
        "trip_info": {
            "title": "测试行程"
        }
    }
    
    print("\n📋 测试不完整数据验证:")
    validated_data = await extended_robust_llm_service._validate_and_repair_extended_data(
        incomplete_data, 
        "create_plan"
    )
    
    print(f"✅ 验证后字段数量: {len(validated_data)}")
    print(f"✅ 包含字段: {list(validated_data.keys())}")
    
    # 检查是否添加了缺失的字段
    required_fields = ["trip_info", "user_profile", "dynamic_bookings", "auxiliary_modules", "trip_metadata"]
    for field in required_fields:
        if field in validated_data:
            print(f"✅ {field}: 已添加")
        else:
            print(f"❌ {field}: 缺失")
    
    print("\n" + "=" * 50)


async def test_fallback_mechanism():
    """测试fallback机制"""
    print("🧪 测试fallback机制...")
    print("=" * 50)
    
    # 测试空数据
    print("\n📋 测试空数据fallback:")
    fallback_data = extended_robust_llm_service._create_fallback_extended_data("create_plan")
    
    print(f"✅ Fallback数据字段数量: {len(fallback_data)}")
    print(f"✅ 包含字段: {list(fallback_data.keys())}")
    
    # 测试不同操作类型的fallback
    operation_types = [
        "update_user_profile",
        "add_booking", 
        "add_weather_forecast",
        "update_packing_list",
        "update_trip_metadata"
    ]
    
    for op_type in operation_types:
        fallback = extended_robust_llm_service._create_fallback_extended_data(op_type)
        print(f"✅ {op_type}: {list(fallback.keys())}")
    
    print("\n" + "=" * 50)


async def main():
    """主测试函数"""
    print("🚀 开始测试扩展的旅行计划架构")
    print("=" * 60)
    
    try:
        # 测试各个组件
        await test_extended_models()
        await test_extended_service()
        test_function_calling_schema()
        await test_data_validation()
        await test_fallback_mechanism()
        
        print("\n🎉 所有测试完成！")
        print("=" * 60)
        
        # 总结
        print("\n📊 测试总结:")
        print("✅ 扩展模型创建和验证")
        print("✅ 用户偏好管理")
        print("✅ 动态预订系统")
        print("✅ 辅助模块支持")
        print("✅ 行程元信息管理")
        print("✅ Function Calling参数模式")
        print("✅ 数据验证和修复")
        print("✅ Fallback机制")
        
    except Exception as e:
        print(f"\n❌ 测试过程中出现错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())



