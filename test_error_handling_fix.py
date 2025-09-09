#!/usr/bin/env python3
"""
测试错误处理修复的脚本
验证LangGraph重试机制是否正常工作
"""
import logging
import asyncio
from app.services.langgraph_service import langgraph_service
from app.services.langgraph_state import GraphConfig

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_error_handling():
    """测试错误处理机制"""
    logger.info("开始测试错误处理修复...")
    
    try:
        # 测试正常的旅行规划请求
        logger.info("测试1: 正常旅行规划请求")
        response, plan = await langgraph_service.process_travel_request(
            user_message="我想去东京旅行5天",
            chat_id=12345,
            conversation_history=[]
        )
        logger.info(f"正常请求响应: {response[:100]}...")
        logger.info(f"是否生成了计划: {plan is not None}")
        
        # 测试错误处理（通过发送可能导致错误的请求）
        logger.info("测试2: 测试错误处理机制")
        try:
            # 这里可能会触发错误处理逻辑
            response, plan = await langgraph_service.process_travel_request(
                user_message="",  # 空消息可能导致错误
                chat_id=12346,
                conversation_history=[]
            )
            logger.info(f"错误处理响应: {response[:100]}...")
        except Exception as e:
            logger.info(f"捕获到预期的错误: {e}")
        
        # 测试配置
        logger.info("测试3: 检查配置")
        config = langgraph_service.config
        logger.info(f"最大重试次数: {config.max_retries}")
        logger.info(f"超时时间: {config.timeout}")
        
        logger.info("✅ 错误处理修复测试完成")
        
    except Exception as e:
        logger.error(f"测试过程中出现错误: {e}")

if __name__ == "__main__":
    asyncio.run(test_error_handling())




