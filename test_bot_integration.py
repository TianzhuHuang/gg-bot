#!/usr/bin/env python3
"""
测试机器人集成功能的脚本
"""
import asyncio
import logging
from app.services.structured_llm_service import StructuredLLMService
from app.handlers.structured_message_handlers import StructuredMessageHandlers
from app.models.travel_plan import TravelPlan

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_bot_integration():
    """测试机器人集成功能"""
    print("🤖 开始测试机器人集成功能...")
    
    # 创建服务实例
    llm_service = StructuredLLMService()
    handlers = StructuredMessageHandlers()
    
    # 测试1: 测试旅行计划生成
    print("\n1️⃣ 测试旅行计划生成...")
    try:
        user_message = "我想去东京 箱根 河口湖，一家人2大一小，准备十一假期出发，玩5天，帮我规划个行程方案吧"
        conversation_history = []
        
        print(f"📝 用户消息: {user_message}")
        print("🔄 调用LLM服务...")
        
        result = await llm_service.generate_travel_plan(user_message, conversation_history)
        
        if result:
            print(f"✅ 成功生成旅行计划: {result.title}")
            print(f"   目的地: {result.destination}")
            print(f"   天数: {result.duration}")
            print(f"   行程数量: {len(result.itinerary)}")
            print(f"   预算: {result.total_budget_estimate}")
            
            # 检查行程详情
            for day in result.itinerary:
                print(f"   第{day.day}天: {day.theme}")
                print(f"     活动数量: {len(day.activities)}")
                for activity in day.activities:
                    print(f"       - {activity.name} ({activity.type})")
                print(f"     预估费用: {day.estimated_cost}")
            
            return True
        else:
            print("❌ 生成旅行计划失败")
            return False
            
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_plan_update():
    """测试计划更新功能"""
    print("\n2️⃣ 测试计划更新功能...")
    try:
        # 先创建一个基础计划
        llm_service = StructuredLLMService()
        
        # 创建测试计划
        test_plan_data = {
            "id": "test_trip_update_123",
            "title": "测试更新行程",
            "destination": "东京",
            "duration": "3天",
            "travel_type": "family",
            "budget_level": "moderate",
            "overview": "测试行程概述",
            "total_budget_estimate": "50000日元",
            "chat_id": 12345,
            "itinerary": [
                {
                    "day": 1,
                    "theme": "第一天",
                    "activities": [
                        {
                            "name": "浅草寺参观",
                            "type": "sightseeing",
                            "location": "浅草寺",
                            "duration": "2小时",
                            "cost": "免费",
                            "description": "参观东京最古老的寺庙",
                            "tips": "建议早上到达",
                            "booking_required": False
                        }
                    ],
                    "meals": [],
                    "transportation": [],
                    "estimated_cost": "1000日元",
                    "tips": "测试建议"
                }
            ],
            "created_by": "test"
        }
        
        existing_plan = TravelPlan(**test_plan_data)
        print(f"📋 现有计划: {existing_plan.title}")
        
        # 测试更新
        update_request = "第一天的行程，我想把秋叶原加进去"
        conversation_history = []
        
        print(f"📝 更新请求: {update_request}")
        print("🔄 调用更新服务...")
        
        updated_plan = await llm_service.update_travel_plan(
            existing_plan, update_request, conversation_history
        )
        
        if updated_plan:
            print(f"✅ 成功更新旅行计划: {updated_plan.title}")
            print(f"   第1天活动数量: {len(updated_plan.itinerary[0].activities)}")
            for activity in updated_plan.itinerary[0].activities:
                print(f"     - {activity.name} ({activity.type})")
            return True
        else:
            print("❌ 更新旅行计划失败")
            return False
            
    except Exception as e:
        print(f"❌ 更新测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """主测试函数"""
    print("🚀 开始机器人集成测试...")
    
    # 测试旅行计划生成
    plan_test = await test_bot_integration()
    
    # 测试计划更新
    update_test = await test_plan_update()
    
    if plan_test and update_test:
        print("\n🎉 所有集成测试通过！机器人功能正常")
        print("\n📱 现在可以向机器人发送以下消息进行测试：")
        print("   - 我想去东京 箱根 河口湖，一家人2大一小，准备十一假期出发，玩5天，帮我规划个行程方案吧")
        print("   - 第一天的行程，我想把秋叶原加进去")
        print("   - 能不能把浅草寺加入第一天的行程啊")
    else:
        print("\n❌ 部分测试失败，需要进一步调试")

if __name__ == "__main__":
    asyncio.run(main())





