#!/usr/bin/env python3
"""
测试结构化LLM服务的脚本
"""
import asyncio
import logging
from app.services.structured_llm_service import StructuredLLMService
from app.models.travel_plan import TravelPlan

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_structured_llm():
    """测试结构化LLM服务"""
    print("🧪 开始测试结构化LLM服务...")
    
    # 创建服务实例
    service = StructuredLLMService()
    
    # 测试1: 检查schema生成
    print("\n1️⃣ 测试schema生成...")
    try:
        schema = service._get_travel_plan_schema()
        print(f"✅ Schema生成成功: {schema}")
        
        # 检查schema结构
        if "function" in schema and "name" in schema["function"]:
            print(f"✅ Function name: {schema['function']['name']}")
        else:
            print("❌ Schema结构不正确")
            return False
            
    except Exception as e:
        print(f"❌ Schema生成失败: {e}")
        return False
    
    # 测试2: 测试简单的旅行计划生成
    print("\n2️⃣ 测试旅行计划生成...")
    try:
        user_message = "我想去东京旅行3天"
        conversation_history = []
        
        print(f"📝 用户消息: {user_message}")
        print("🔄 调用LLM服务...")
        
        result = await service.generate_travel_plan(user_message, conversation_history)
        
        if result:
            print(f"✅ 成功生成旅行计划: {result.title}")
            print(f"   目的地: {result.destination}")
            print(f"   天数: {result.duration}")
            print(f"   行程数量: {len(result.itinerary)}")
            return True
        else:
            print("❌ 生成旅行计划失败")
            return False
            
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_travel_plan_model():
    """测试TravelPlan模型"""
    print("\n3️⃣ 测试TravelPlan模型...")
    try:
        # 创建一个简单的TravelPlan实例
        test_data = {
            "id": "test_trip_123",
            "title": "测试行程",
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
                            "name": "测试活动",
                            "type": "sightseeing",
                            "location": "东京",
                            "duration": "2小时",
                            "cost": "免费",
                            "description": "测试活动描述",
                            "tips": "测试建议",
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
        
        # 创建TravelPlan对象
        travel_plan = TravelPlan(**test_data)
        print(f"✅ TravelPlan模型测试成功: {travel_plan.title}")
        
        # 测试JSON schema生成
        schema = travel_plan.model_json_schema()
        print(f"✅ JSON Schema生成成功，包含 {len(schema.get('properties', {}))} 个属性")
        
        return True
        
    except Exception as e:
        print(f"❌ TravelPlan模型测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """主测试函数"""
    print("🚀 开始结构化LLM服务测试...")
    
    # 测试TravelPlan模型
    model_test = await test_travel_plan_model()
    if not model_test:
        print("❌ TravelPlan模型测试失败，停止测试")
        return
    
    # 测试结构化LLM服务
    llm_test = await test_structured_llm()
    
    if llm_test:
        print("\n🎉 所有测试通过！结构化LLM服务工作正常")
    else:
        print("\n❌ 测试失败，需要修复问题")

if __name__ == "__main__":
    asyncio.run(main())
