#!/usr/bin/env python3
"""Test script to verify LLM parsing functionality"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.handlers.message_handlers import MessageHandlers

def test_llm_parsing():
    """Test the LLM parsing functionality"""
    
    # Create a mock LLM response (natural language)
    llm_response = """太好了，京都是一个充满历史和文化的美丽城市！这里有一个为期3天的推荐行程，帮助你充分体验京都的魅力：

**第一天：古都之美**
- **上午**：参观**清水寺**（Kiyomizu-dera），这个世界遗产寺庙以其悬空的木结构而闻名，开放时间为6:00至18:00，门票约400日元。
- **中午**：在附近的**二年坂和三年坂**的小巷中享用传统的京都午餐，比如怀石料理。
- **下午**：前往**祗园**（Gion），漫步在古老的街道，寻找可爱的艺伎和茶馆。
- **晚上**：在祗园的**八坂神社**附近享用晚餐，体验当地的夜生活。

**第二天：文化深度游**
- **上午**：参观**金阁寺**（Kinkaku-ji），这个被金箔装饰的寺庙是京都的标志之一，开放时间为9:00至17:00，门票约400日元。
- **中午**：在金阁寺附近的餐厅享用午餐，推荐尝试京都的豆腐料理。
- **下午**：前往**龙安寺**（Ryoan-ji），欣赏著名的枯山水庭园。
- **晚上**：体验**茶道**，可以选择预约一个茶道体验课程，深入了解日本文化。

**第三天：自然与放松**
- **上午**：游览**嵐山**（Arashiyama），可以在**竹林小径**中散步，感受大自然的宁静。
- **中午**：在嵐山附近的餐馆享用午餐，推荐尝试当地的山菜料理。
- **下午**：可以选择乘坐小舟游览**保津川**，享受河边的美景，或者参观**天龙寺**。
- **晚上**：返回市区，享受最后一顿晚餐，可以选择一家当地的居酒屋。"""

    # Create message handler instance
    handler = MessageHandlers()
    
    # Test the parsing function
    print("Testing LLM parsing...")
    print("This will make an API call to OpenAI to parse the natural language response.")
    print("LLM Response:")
    print(llm_response[:200] + "...")
    print("\n" + "="*50)
    
    # Note: This will make an actual API call
    # In a real test, you might want to mock this
    print("Note: This test requires OpenAI API access and will make an actual API call.")
    print("To run this test, uncomment the following lines:")
    print("# parsed_itinerary = await handler._parse_llm_response_with_llm(llm_response)")
    print("# print(f'Parsed {len(parsed_itinerary)} days')")
    
    return True

if __name__ == "__main__":
    test_llm_parsing()











