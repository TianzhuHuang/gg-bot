#!/usr/bin/env python3
"""
测试稳健的LLM架构
验证双通道输出、JSON修复、DSL和状态机的功能
"""
import sys
import os
import asyncio
import json
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.robust_llm_service import robust_llm_service
from app.utils.robust_json_parser import robust_json_parser
from app.utils.travel_dsl import travel_dsl
from app.services.langgraph_state_machine import travel_state_machine


async def test_dual_channel_parsing():
    """测试双通道解析功能"""
    print("🧪 测试双通道解析功能...")
    print("=" * 50)
    
    # 测试用例
    test_cases = [
        {
            "name": "完整双通道响应",
            "input": '''[自然语言回复]
我为您找到了几个不错的航班选择：

**方案A - 全日空 (ANA)**
- 去程：NH 968，上海浦东 10:20 → 东京羽田 14:00
- 回程：NH 969，东京羽田 17:00 → 上海浦东 20:15

---
[结构化JSON，仅供系统使用]
{
  "flight_options": [
    {
      "option_id": "A",
      "airline": "全日空 (ANA)",
      "outbound": {
        "flight_number": "NH 968",
        "departure_airport": "上海浦东国际机场",
        "departure_code": "PVG",
        "departure_time": "10:20",
        "arrival_airport": "东京羽田机场",
        "arrival_code": "HND",
        "arrival_time": "14:00"
      }
    }
  ]
}'''
        },
        {
            "name": "只有自然语言",
            "input": "我为您找到了几个不错的航班选择，包括全日空和中国东方航空。"
        },
        {
            "name": "格式错误的JSON",
            "input": '''[自然语言回复]
这是航班信息

---
[结构化JSON，仅供系统使用]
{
  "flight_options": [
    {
      "option_id": "A",
      "airline": "全日空 (ANA)",
      "outbound": {
        "flight_number": "NH 968",
        "departure_airport": "上海浦东国际机场",
        "departure_code": "PVG",
        "departure_time": "10:20",
        "arrival_airport": "东京羽田机场",
        "arrival_code": "HND",
        "arrival_time": "14:00"
      }
    }
  ]
  // 注意这里缺少右括号
}'''
        }
    ]
    
    for test_case in test_cases:
        print(f"\n📋 测试: {test_case['name']}")
        
        natural_response, structured_data = robust_json_parser.parse_dual_channel_response(test_case['input'])
        
        print(f"✅ 自然语言部分: {natural_response[:100]}...")
        print(f"✅ 结构化数据: {json.dumps(structured_data, ensure_ascii=False, indent=2) if structured_data else 'None'}")
    
    print("\n" + "=" * 50)


def test_dsl_parsing():
    """测试DSL解析功能"""
    print("🧪 测试DSL解析功能...")
    print("=" * 50)
    
    # 测试用例
    test_cases = [
        {
            "name": "航班预订DSL",
            "input": '''
ADD_DESTINATION("东京")
SET_DURATION("5天")
ADD_FLIGHT("NH968", "上海浦东→东京羽田", "10:20-14:00")
ADD_FLIGHT("NH969", "东京羽田→上海浦东", "17:00-20:15")
'''
        },
        {
            "name": "行程规划DSL",
            "input": '''
ADD_DESTINATION("东京")
SET_DURATION("3天")
ADD_ACTIVITY("东京迪士尼乐园", "sightseeing", "千叶县", "全天", "8000日元")
ADD_ACTIVITY("浅草寺", "cultural", "台东区", "上午", "免费")
ADD_HOTEL("东京站酒店", "东京站", "15000日元/晚")
'''
        }
    ]
    
    for test_case in test_cases:
        print(f"\n📋 测试: {test_case['name']}")
        
        result = travel_dsl.parse_dsl_commands(test_case['input'])
        
        print(f"✅ 解析结果:")
        print(f"  目的地: {result.get('trip_info', {}).get('destination', 'N/A')}")
        print(f"  天数: {result.get('trip_info', {}).get('duration', 'N/A')}")
        print(f"  航班数: {len(result.get('flights', []))}")
        print(f"  活动数: {len(result.get('itinerary', []))}")
        print(f"  酒店数: {len(result.get('hotels', []))}")
    
    print("\n" + "=" * 50)


def test_state_machine():
    """测试状态机功能"""
    print("🧪 测试状态机功能...")
    print("=" * 50)
    
    # 测试用例
    test_cases = [
        {
            "name": "航班查询",
            "input": "帮我找10月1日上海到东京的航班"
        },
        {
            "name": "行程规划",
            "input": "我想规划一个东京3天家庭游"
        },
        {
            "name": "一般旅行咨询",
            "input": "我想去日本旅行，有什么建议吗？"
        }
    ]
    
    for test_case in test_cases:
        print(f"\n📋 测试: {test_case['name']}")
        
        result = travel_state_machine.process_request(test_case['input'])
        
        print(f"✅ 意图: {result.get('intent', 'N/A')}")
        print(f"✅ 成功: {result.get('success', False)}")
        print(f"✅ 置信度: {result.get('confidence', 0.0)}")
        print(f"✅ 自然语言响应: {result.get('natural_response', 'N/A')[:100]}...")
    
    print("\n" + "=" * 50)


async def test_robust_service():
    """测试稳健服务"""
    print("🧪 测试稳健服务...")
    print("=" * 50)
    
    # 测试用例
    test_cases = [
        {
            "name": "航班查询",
            "input": "帮我找10月1日上海到东京的航班，10月5日返回"
        },
        {
            "name": "行程规划",
            "input": "我想规划一个东京3天家庭游，包含迪士尼乐园"
        }
    ]
    
    for test_case in test_cases:
        print(f"\n📋 测试: {test_case['name']}")
        
        # 测试状态机方式
        result = await robust_llm_service.process_travel_request(
            test_case['input'], 
            use_state_machine=True
        )
        
        print(f"✅ 状态机结果:")
        print(f"  成功: {result.get('success', False)}")
        print(f"  意图: {result.get('intent', 'N/A')}")
        print(f"  置信度: {result.get('confidence', 0.0)}")
        print(f"  响应: {result.get('natural_response', 'N/A')[:100]}...")
        
        # 测试DSL fallback
        dsl_result = await robust_llm_service.process_with_dsl_fallback(test_case['input'])
        
        print(f"✅ DSL结果:")
        print(f"  成功: {dsl_result.get('success', False)}")
        print(f"  意图: {dsl_result.get('intent', 'N/A')}")
        print(f"  置信度: {dsl_result.get('confidence', 0.0)}")
        print(f"  响应: {dsl_result.get('natural_response', 'N/A')[:100]}...")
    
    print("\n" + "=" * 50)


async def test_retry_mechanism():
    """测试重试机制"""
    print("🧪 测试重试机制...")
    print("=" * 50)
    
    test_input = "帮我找10月1日上海到东京的航班"
    
    # 测试不同的重试策略
    strategies = [
        ["state_machine", "dual_channel", "dsl_fallback"],
        ["dsl_fallback", "state_machine"],
        ["dual_channel"]
    ]
    
    for i, strategy in enumerate(strategies):
        print(f"\n📋 测试策略组合 {i+1}: {strategy}")
        
        result = await robust_llm_service.process_with_retry(
            test_input,
            retry_strategies=strategy
        )
        
        print(f"✅ 成功: {result.get('success', False)}")
        print(f"✅ 意图: {result.get('intent', 'N/A')}")
        print(f"✅ 置信度: {result.get('confidence', 0.0)}")
        if result.get('error'):
            print(f"❌ 错误: {result.get('error', 'N/A')}")
    
    print("\n" + "=" * 50)


async def main():
    """主测试函数"""
    print("🚀 开始测试稳健的LLM架构")
    print("=" * 60)
    
    try:
        # 测试各个组件
        await test_dual_channel_parsing()
        test_dsl_parsing()
        test_state_machine()
        await test_robust_service()
        await test_retry_mechanism()
        
        print("\n🎉 所有测试完成！")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 测试过程中出现错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())



