#!/usr/bin/env python3
"""
LangGraph 集成测试脚本
测试 LangGraph 旅行规划系统的各个组件
"""
import asyncio
import logging
import sys
import os

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.langgraph_service import langgraph_service
from app.services.langgraph_state import TravelPlan, DayPlan, Activity, ActivityType

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_langgraph_integration():
    """测试 LangGraph 集成"""
    logger.info("开始测试 LangGraph 集成")
    
    try:
        # 测试1: 创建新计划
        logger.info("测试1: 创建新计划")
        response1, plan1 = await langgraph_service.process_travel_request(
            user_message="我想去东京 箱根 河口湖，一家人2大一小，准备十一假期出发，玩5天，帮我规划个行程方案吧",
            chat_id=12345,
            conversation_history=[]
        )
        
        logger.info(f"创建计划响应: {response1[:100]}...")
        logger.info(f"创建计划成功: {plan1 is not None}")
        
        if plan1:
            logger.info(f"计划ID: {plan1.id}")
            logger.info(f"计划标题: {plan1.title}")
            logger.info(f"目的地: {plan1.destination}")
            logger.info(f"天数: {plan1.duration}")
            logger.info(f"行程天数: {len(plan1.itinerary)}")
            
            # 测试2: 更新计划 - 添加活动
            logger.info("测试2: 更新计划 - 添加活动")
            response2, plan2 = await langgraph_service.process_travel_request(
                user_message="第一天的行程加入涩谷，我们去转转",
                chat_id=12345,
                conversation_history=[]
            )
            
            logger.info(f"更新计划响应: {response2[:100]}...")
            logger.info(f"更新计划成功: {plan2 is not None}")
            
            if plan2:
                logger.info(f"更新后计划ID: {plan2.id}")
                logger.info(f"第一天活动数量: {len(plan2.itinerary[0].activities) if plan2.itinerary else 0}")
                
                # 测试3: 再次更新计划
                logger.info("测试3: 再次更新计划")
                response3, plan3 = await langgraph_service.process_travel_request(
                    user_message="第二天的行程加入浅草寺",
                    chat_id=12345,
                    conversation_history=[]
                )
                
                logger.info(f"再次更新响应: {response3[:100]}...")
                logger.info(f"再次更新成功: {plan3 is not None}")
        
        # 测试4: 获取图信息
        logger.info("测试4: 获取图信息")
        graph_info = langgraph_service.get_graph_info()
        logger.info(f"图信息: {graph_info}")
        
        # 测试5: 获取图可视化
        logger.info("测试5: 获取图可视化")
        visualization = langgraph_service.get_graph_visualization()
        logger.info(f"图可视化长度: {len(visualization)}")
        
        # 测试6: 获取处理统计
        logger.info("测试6: 获取处理统计")
        stats = langgraph_service.get_processing_stats()
        logger.info(f"处理统计: {stats}")
        
        logger.info("LangGraph 集成测试完成")
        
    except Exception as e:
        logger.error(f"测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()


async def test_langgraph_components():
    """测试 LangGraph 各个组件"""
    logger.info("开始测试 LangGraph 组件")
    
    try:
        from app.services.langgraph_builder import LangGraphBuilder
        from app.services.langgraph_state import GraphConfig
        
        # 测试图构建器
        config = GraphConfig(enable_debug=True)
        builder = LangGraphBuilder(config)
        
        # 测试处理消息
        result = builder.process_message(
            user_message="我想去北京玩3天",
            chat_id=54321,
            current_plan=None,
            travel_context={}
        )
        
        logger.info(f"图构建器测试结果: {result}")
        
        # 测试图信息
        graph_info = builder.get_node_info()
        logger.info(f"图节点信息: {graph_info}")
        
        logger.info("LangGraph 组件测试完成")
        
    except Exception as e:
        logger.error(f"组件测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()


async def main():
    """主函数"""
    logger.info("开始 LangGraph 集成测试")
    
    # 测试组件
    await test_langgraph_components()
    
    # 测试集成
    await test_langgraph_integration()
    
    logger.info("所有测试完成")


if __name__ == "__main__":
    asyncio.run(main())





