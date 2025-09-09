#!/usr/bin/env python3
"""
测试bot响应的脚本
"""
import asyncio
import aiohttp
import json
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

async def test_bot_response():
    """测试bot是否能正常响应"""
    bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
    if not bot_token:
        print("❌ 未找到TELEGRAM_BOT_TOKEN环境变量")
        return
    
    print(f"🤖 Bot Token: {bot_token[:10]}...")
    
    # 获取bot信息
    async with aiohttp.ClientSession() as session:
        try:
            # 获取bot信息
            async with session.get(f"https://api.telegram.org/bot{bot_token}/getMe") as response:
                if response.status == 200:
                    data = await response.json()
                    bot_info = data.get('result', {})
                    print(f"✅ Bot信息获取成功:")
                    print(f"   名称: {bot_info.get('first_name')}")
                    print(f"   用户名: @{bot_info.get('username')}")
                    print(f"   ID: {bot_info.get('id')}")
                    print(f"   状态: {bot_info.get('is_bot')}")
                else:
                    print(f"❌ 获取bot信息失败: HTTP {response.status}")
                    return
            
            # 获取更新
            async with session.get(f"https://api.telegram.org/bot{bot_token}/getUpdates") as response:
                if response.status == 200:
                    data = await response.json()
                    updates = data.get('result', [])
                    print(f"\n📨 最近的更新数量: {len(updates)}")
                    
                    if updates:
                        print("最近的更新:")
                        for update in updates[-3:]:  # 显示最近3个更新
                            message = update.get('message', {})
                            if message:
                                chat = message.get('chat', {})
                                user = message.get('from', {})
                                text = message.get('text', '')
                                print(f"   - 用户: {user.get('first_name', 'Unknown')} ({user.get('id')})")
                                print(f"     聊天: {chat.get('type')} ({chat.get('id')})")
                                print(f"     消息: {text[:50]}...")
                    else:
                        print("   没有最近的更新")
                else:
                    print(f"❌ 获取更新失败: HTTP {response.status}")
                    
        except Exception as e:
            print(f"❌ 测试过程中出现错误: {e}")

if __name__ == "__main__":
    asyncio.run(test_bot_response())




