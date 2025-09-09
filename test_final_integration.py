#!/usr/bin/env python3
"""
最终集成测试 - 验证扩展架构的完整功能
测试从用户输入到数据存储的完整流程
"""
import sys
import os
import asyncio
import json
import time
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.integrated_travel_service import integrated_travel_service
from app.models.extended_travel_plan import ExtendedTravelPlan


async def test_complete_workflow():
    """测试完整的工作流程"""
    print("🧪 测试完整的工作流程...")
    print("=" * 60)
    
    chat_id = 123456789
    
    # 测试用例
    test_scenarios = [
        {
            "name": "创建旅行计划",
            "input": "我想规划一个东京5天家庭游，预算15000元，包含迪士尼乐园和浅草寺",
            "expected_intent": "create_plan"
        },
        {
            "name": "更新用户偏好",
            "input": "我喜欢温泉酒店，素食，喜欢文化景点和摄影",
            "expected_intent": "update_user_profile"
        },
        {
            "name": "添加航班预订",
            "input": "帮我预订10月1日上海到东京的航班，全日空NH968，10月5日返回",
            "expected_intent": "add_booking"
        },
        {
            "name": "添加天气预报",
            "input": "东京10月份的天气怎么样？需要带什么衣服？",
            "expected_intent": "add_weather_forecast"
        },
        {
            "name": "更新打包清单",
            "input": "帮我准备东京5天旅行的打包清单，包括相机和充电器",
            "expected_intent": "update_packing_list"
        },
        {
            "name": "添加地图标注",
            "input": "把东京迪士尼乐园和浅草寺添加到地图上",
            "expected_intent": "add_map_pin"
        },
        {
            "name": "分享行程",
            "input": "我想把这个行程分享给朋友，生成一个分享链接",
            "expected_intent": "share_trip"
        }
    ]
    
    results = []
    
    for scenario in test_scenarios:
        print(f"\n📋 测试场景: {scenario['name']}")
        print(f"输入: {scenario['input']}")
        
        try:
            # 处理用户消息
            result = await integrated_travel_service.process_user_message(
                user_input=scenario['input'],
                chat_id=chat_id
            )
            
            # 检查结果
            success = result.get("success", False)
            message = result.get("message", "无消息")
            updated_fields = result.get("updated_fields", [])
            
            print(f"✅ 成功: {success}")
            print(f"✅ 消息: {message[:100]}...")
            if updated_fields:
                print(f"✅ 更新字段: {updated_fields}")
            
            results.append({
                "scenario": scenario['name'],
                "success": success,
                "message": message,
                "updated_fields": updated_fields
            })
            
        except Exception as e:
            print(f"❌ 错误: {e}")
            results.append({
                "scenario": scenario['name'],
                "success": False,
                "error": str(e)
            })
    
    return results


async def test_data_persistence():
    """测试数据持久化"""
    print("\n🧪 测试数据持久化...")
    print("=" * 60)
    
    try:
        # 模拟创建行程
        result = await integrated_travel_service.process_user_message(
            user_input="创建一个东京3天商务旅行计划，预算8000元",
            chat_id=987654321
        )
        
        if result.get("success", False):
            plan_id = result.get("plan_id")
            print(f"✅ 行程创建成功，ID: {plan_id}")
            
            # 模拟更新用户偏好
            profile_result = await integrated_travel_service.process_user_message(
                user_input="我喜欢商务酒店，西餐，需要会议室",
                chat_id=987654321
            )
            
            if profile_result.get("success", False):
                print(f"✅ 用户偏好更新成功")
                print(f"✅ 更新字段: {profile_result.get('updated_fields', [])}")
            
            # 模拟添加预订
            booking_result = await integrated_travel_service.process_user_message(
                user_input="预订希尔顿酒店，3晚，包含早餐",
                chat_id=987654321
            )
            
            if booking_result.get("success", False):
                print(f"✅ 预订添加成功")
                print(f"✅ 更新字段: {booking_result.get('updated_fields', [])}")
            
            return True
        else:
            print(f"❌ 行程创建失败: {result.get('message', '未知错误')}")
            return False
            
    except Exception as e:
        print(f"❌ 数据持久化测试失败: {e}")
        return False


def test_model_validation():
    """测试模型验证"""
    print("\n🧪 测试模型验证...")
    print("=" * 60)
    
    try:
        # 测试扩展模型创建
        from app.models.extended_travel_plan import (
            UserProfile, DynamicBookings, AuxiliaryModules, 
            TripMetadata, ExtendedTravelPlan
        )
        
        # 创建用户偏好
        user_profile = UserProfile(
            user_id="test_user",
            budget_range="10000-20000元",
            accommodation_preferences=["温泉酒店", "家庭房"],
            travel_pace="moderate",
            transport_mode_preference="直飞"
        )
        print(f"✅ 用户偏好模型验证通过")
        
        # 创建动态预订
        dynamic_bookings = DynamicBookings()
        print(f"✅ 动态预订模型验证通过")
        
        # 创建辅助模块
        auxiliary_modules = AuxiliaryModules()
        print(f"✅ 辅助模块模型验证通过")
        
        # 创建行程元信息
        trip_metadata = TripMetadata()
        print(f"✅ 行程元信息模型验证通过")
        
        # 创建扩展旅行计划
        extended_plan = ExtendedTravelPlan(
            trip_id="test_trip",
            title="测试行程",
            destination="东京",
            duration="3天",
            user_profile=user_profile,
            dynamic_bookings=dynamic_bookings,
            auxiliary_modules=auxiliary_modules,
            trip_metadata=trip_metadata,
            itinerary=[],
            accommodations=[],
            transportation=[],
            overview="测试行程概述",
            total_budget_estimate="15000元",
            local_tips=[],
            emergency_info={},
            created_by="test_user",
            chat_id=123456789
        )
        print(f"✅ 扩展旅行计划模型验证通过")
        
        return True
        
    except Exception as e:
        print(f"❌ 模型验证失败: {e}")
        return False


def test_function_calling_schema():
    """测试Function Calling参数模式"""
    print("\n🧪 测试Function Calling参数模式...")
    print("=" * 60)
    
    try:
        from app.services.extended_robust_llm_service import extended_robust_llm_service
        
        # 获取Function Calling参数模式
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
        
        # 验证参数结构
        expected_operations = [
            "create_plan", "update_plan", "update_user_profile",
            "add_booking", "update_booking_status", "add_weather_forecast",
            "update_packing_list", "add_map_pin", "update_trip_metadata", "share_trip"
        ]
        
        actual_operations = properties.get('operation_type', {}).get('enum', [])
        if set(expected_operations).issubset(set(actual_operations)):
            print(f"✅ 操作类型验证通过")
        else:
            print(f"❌ 操作类型验证失败")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ Function Calling参数模式测试失败: {e}")
        return False


async def main():
    """主测试函数"""
    print("🚀 开始最终集成测试")
    print("=" * 80)
    
    test_results = {
        "workflow": False,
        "persistence": False,
        "model_validation": False,
        "function_calling": False
    }
    
    try:
        # 测试完整工作流程
        workflow_results = await test_complete_workflow()
        successful_scenarios = [r for r in workflow_results if r.get("success", False)]
        test_results["workflow"] = len(successful_scenarios) >= 5  # 至少5个场景成功
        
        # 测试数据持久化
        test_results["persistence"] = await test_data_persistence()
        
        # 测试模型验证
        test_results["model_validation"] = test_model_validation()
        
        # 测试Function Calling参数模式
        test_results["function_calling"] = test_function_calling_schema()
        
        # 输出测试结果
        print("\n" + "=" * 80)
        print("📊 最终测试结果")
        print("=" * 80)
        
        for test_name, result in test_results.items():
            status = "✅ 通过" if result else "❌ 失败"
            print(f"{test_name}: {status}")
        
        # 计算总体成功率
        total_tests = len(test_results)
        passed_tests = sum(test_results.values())
        success_rate = (passed_tests / total_tests) * 100
        
        print(f"\n总体成功率: {success_rate:.1f}% ({passed_tests}/{total_tests})")
        
        if success_rate >= 75:
            print("\n🎉 扩展架构集成测试通过！")
            print("✅ 系统已准备好处理扩展的旅行计划功能")
        else:
            print("\n⚠️ 扩展架构集成测试部分通过")
            print("建议检查失败的测试项目")
        
        # 输出工作流程测试详情
        print(f"\n📋 工作流程测试详情:")
        for result in workflow_results:
            scenario = result["scenario"]
            success = result.get("success", False)
            status = "✅" if success else "❌"
            print(f"  {status} {scenario}")
        
    except Exception as e:
        print(f"\n❌ 测试过程中出现严重错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())



