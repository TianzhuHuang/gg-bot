#!/usr/bin/env python3
"""
详细分析JSON结构问题
"""

import re
import json

# 从控制台日志中提取的LLM原始输出
llm_response = '''{
  "id": "trip_7538294547_1757045971",
  "title": "东京、箱根、河口湖家庭之旅",
  "destination": "东京、箱根、河口湖",
  "duration": "5天",
  "travel_type": "family",
  "budget_level": "moderate",
  "overview": "这是一趟适合家庭出行的旅行，涵盖了东京的城市游玩、箱根的温泉放松和河口湖 的自然美景。",
  "itinerary": [
    {
      "day": 1,
      "theme": "抵达东京",
      "activities": [
        {
          "name": "抵达东京羽田机场",
          "type": "transportation",
          "location": "东京羽田机场（HND）",
          "duration": "N/A",
          "cost": "机票费用",
          "description": "乘坐中国国航（CA）或全日空（NH）直飞东京。",
          "tips": "提前预定机票以获得更好的价格。",
          "booking_required": true
        }
      ],
      "meals": [],
      "transportation": [],
      "estimated_cost": "机票费用依据选择而定",
      "tips": "选择白天航班，避免夜间航班带来的疲劳。"
    },
    {
      "day": 2,
      "theme": "东京游玩",
      "activities": [
        {
          "name": "参观上野公园",
          "type": "sightseeing",
          "location": "上野公园",
          "duration": "3小时",
          "cost": "免费",
          "description": "欣赏公园内的自然风光和博物馆。",
          "tips": "适合带小孩的家庭，孩子可以在公园内玩耍。",
          "booking_required": false
        },
        {
          "name": "游览东京塔",
          "type": "sightseeing",
          "location": "东京塔",
          "duration": "2小时",
          "cost": "约300日元",
          "description": "登塔欣赏东京全景。",
          "tips": "建议选择晴天前往，视野最佳。",
          "booking_required": false
        }
      ],
      "meals": [],
      "transportation": [],
      "estimated_cost": "约600日元（活动费用）",
      "tips": "午餐可以选择在秋叶原的主题餐厅，适合全家体验。"
    },
    {
      "day": 3,
      "theme": "前往箱根",
      "activities": [
        {
          "name": "乘坐小田急电铁前往箱根",
          "type": "transportation",
          "location": "东京到箱根",
          "duration": "1.5小时",
          "cost": "约2000日元",
          "description": "体验日本的铁路旅行，沿途风景优美。",
          "tips": "建议提前购买小田急票。",
          "booking_required": false
        },
        {
          "name": "享受强罗温泉",
          "type": "relaxation",
          "location": "强罗温泉",
          "duration": "2-3小时",
          "cost": "约1500日元",
          "description": "放松身心，享受温泉。",
          "tips": "带好泳衣和毛巾。",
          "booking_required": false
        }
      ],
      "meals": [],
      "transportation": [],
      "estimated_cost": "约3500日元（活动费用）",
      "tips": "温泉设施适合家庭，确保选择家庭友好的温泉。"
    },
    {
      "day": 4,
      "theme": "前往河口湖",
      "activities": [
        {
          "name": "乘坐巴士前往河口湖",
          "type": "transportation",
          "location": "箱根到河口湖",
          "duration": "1小时",
          "cost": "约1000日元",
          "description": "舒适便捷的巴士旅行。",
          "tips": "查看时刻表，确保不误车。",
          "booking_required": false
        },
        {
          "name": "体验河口湖游船",
          "type": "sightseeing",
          "location": "河口湖",
          "duration": "1.5小时",
          "cost": "约1000日元'''

def analyze_json_structure():
    print("🔍 详细分析JSON结构...")
    
    # 提取JSON部分
    match = re.search(r'\{.*\}', llm_response, re.DOTALL)
    if not match:
        print("❌ 无法提取JSON部分")
        return
    
    json_str = match.group(0)
    print(f"JSON长度: {len(json_str)} 字符")
    
    # 按行分析
    lines = json_str.split('\n')
    print(f"总行数: {len(lines)}")
    
    # 显示最后10行
    print("\n📋 最后10行内容:")
    for i in range(max(0, len(lines)-10), len(lines)):
        line_num = i + 1
        line_content = lines[i]
        print(f"{line_num:3d}: {repr(line_content)}")
    
    # 分析括号嵌套
    print("\n🔢 括号嵌套分析:")
    brace_level = 0
    bracket_level = 0
    
    for i, char in enumerate(json_str):
        if char == '{':
            brace_level += 1
        elif char == '}':
            brace_level -= 1
        elif char == '[':
            bracket_level += 1
        elif char == ']':
            bracket_level -= 1
        
        # 在最后100个字符中显示括号状态
        if i >= len(json_str) - 100:
            print(f"位置 {i}: '{char}' -> 大括号层级: {brace_level}, 中括号层级: {bracket_level}")
    
    print(f"\n最终状态: 大括号层级: {brace_level}, 中括号层级: {bracket_level}")
    
    # 尝试手动修复
    print("\n🔧 尝试手动修复...")
    
    # 找到最后一个完整的对象
    # 从后往前找，找到第一个完整的}或]
    last_complete_pos = -1
    for i in range(len(json_str) - 1, -1, -1):
        char = json_str[i]
        if char in '}]':
            # 检查这个字符是否是完整的结束
            # 简单检查：前面应该有对应的开始字符
            if char == '}' and i > 0:
                # 找到对应的{
                brace_count = 0
                for j in range(i-1, -1, -1):
                    if json_str[j] == '}':
                        brace_count += 1
                    elif json_str[j] == '{':
                        if brace_count == 0:
                            last_complete_pos = i
                            break
                        brace_count -= 1
            elif char == ']' and i > 0:
                # 找到对应的[
                bracket_count = 0
                for j in range(i-1, -1, -1):
                    if json_str[j] == ']':
                        bracket_count += 1
                    elif json_str[j] == '[':
                        if bracket_count == 0:
                            last_complete_pos = i
                            break
                        bracket_count -= 1
            
            if last_complete_pos > 0:
                break
    
    if last_complete_pos > 0:
        print(f"找到最后一个完整位置: {last_complete_pos}")
        truncated_json = json_str[:last_complete_pos + 1]
        print(f"截断后长度: {len(truncated_json)}")
        print(f"截断后结尾: ...{truncated_json[-50:]}")
        
        # 补齐缺失的括号
        missing_braces = truncated_json.count("{") - truncated_json.count("}")
        missing_brackets = truncated_json.count("[") - truncated_json.count("]")
        
        print(f"需要补齐: {missing_braces} 个大括号, {missing_brackets} 个中括号")
        
        fixed_json = truncated_json
        if missing_brackets > 0:
            fixed_json += ']' * missing_brackets
        if missing_braces > 0:
            fixed_json += '}' * missing_braces
        
        print(f"修复后长度: {len(fixed_json)}")
        print(f"修复后结尾: ...{fixed_json[-50:]}")
        
        # 测试解析
        try:
            parsed = json.loads(fixed_json)
            print("✅ 修复成功！JSON可以正常解析")
            print(f"解析结果包含字段: {list(parsed.keys())}")
            if 'itinerary' in parsed:
                print(f"行程天数: {len(parsed['itinerary'])}")
                for i, day in enumerate(parsed['itinerary']):
                    print(f"  第{i+1}天: {day.get('theme', '未知主题')}")
        except Exception as e:
            print(f"❌ 修复失败: {e}")
    else:
        print("❌ 无法找到合适的截断点")

if __name__ == "__main__":
    print("=" * 60)
    print("🔧 详细JSON结构分析")
    print("=" * 60)
    
    analyze_json_structure()










