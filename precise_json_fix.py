#!/usr/bin/env python3
"""
精确JSON修复工具
"""

import re
import json

def precise_fix_json(text: str) -> str:
    """
    精确修复JSON，处理具体的截断问题
    """
    if not text:
        return ""
    
    # 替换奇怪的引号
    text = text.replace(""", '"').replace(""", '"').replace("'", "'").replace("'", "'")
    
    # 去掉结尾多余逗号
    text = re.sub(r',\s*([\]}])', r'\1', text)
    
    # 检测截断模式
    lines = text.split('\n')
    if not lines:
        return text
    
    # 检查最后几行是否完整
    last_line = lines[-1].strip()
    
    # 如果最后一行以冒号、逗号或引号结尾，说明被截断了
    if (last_line.endswith(':') or 
        last_line.endswith(',') or 
        last_line.endswith('"') or
        last_line.endswith('"') or
        (last_line and not last_line.endswith(('}', ']', 'true', 'false', 'null')))):
        
        # 移除最后一行不完整的内容
        lines = lines[:-1]
        text = '\n'.join(lines)
        
        # 去掉最后可能的多余逗号
        text = re.sub(r',\s*$', '', text)
    
    # 检查是否需要添加逗号
    # 如果最后一个字符是}或]，但前面没有逗号，可能需要添加
    if text and text[-1] in '}]':
        # 检查前面是否有逗号
        # 找到最后一个}或]的位置
        last_bracket_pos = -1
        for i in range(len(text) - 1, -1, -1):
            if text[i] in '}]':
                last_bracket_pos = i
                break
        
        if last_bracket_pos > 0:
            # 检查这个位置前面是否有逗号
            before_bracket = text[:last_bracket_pos].rstrip()
            if before_bracket and not before_bracket.endswith(','):
                # 检查是否需要添加逗号
                # 如果这是在数组或对象中，可能需要逗号
                # 简单检查：如果前面有{或[，可能需要逗号
                if before_bracket[-1] in '{[':
                    # 不需要逗号
                    pass
                else:
                    # 可能需要逗号，但这里比较复杂，先不处理
                    pass
    
    # 补齐缺失的括号
    missing_braces = text.count("{") - text.count("}")
    missing_brackets = text.count("[") - text.count("]")
    
    # 按正确顺序补齐括号
    if missing_brackets > 0:
        text += ']' * missing_brackets
    if missing_braces > 0:
        text += '}' * missing_braces
    
    return text

def test_precise_fix():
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
    
    print("🔍 测试精确JSON修复...")
    print(f"原始长度: {len(llm_response)} 字符")
    print(f"原始结尾: ...{llm_response[-50:]}")
    
    # 提取JSON部分
    match = re.search(r'\{.*\}', llm_response, re.DOTALL)
    if not match:
        print("❌ 无法提取JSON部分")
        return
    
    json_str = match.group(0)
    print(f"\n提取的JSON长度: {len(json_str)} 字符")
    
    # 精确修复
    fixed_json = precise_fix_json(json_str)
    print(f"修复后长度: {len(fixed_json)} 字符")
    print(f"修复后结尾: ...{fixed_json[-50:]}")
    
    # 测试解析
    try:
        parsed = json.loads(fixed_json)
        print("\n✅ 修复成功！JSON可以正常解析")
        print(f"解析结果包含字段: {list(parsed.keys())}")
        if 'itinerary' in parsed:
            print(f"行程天数: {len(parsed['itinerary'])}")
            for i, day in enumerate(parsed['itinerary']):
                print(f"  第{i+1}天: {day.get('theme', '未知主题')}")
        return True
    except Exception as e:
        print(f"\n❌ 修复失败: {e}")
        print(f"错误位置: {str(e)}")
        
        # 尝试找到错误位置
        try:
            json.loads(fixed_json)
        except json.JSONDecodeError as je:
            print(f"JSON错误详情: {je}")
            if hasattr(je, 'pos'):
                print(f"错误位置: {je.pos}")
                print(f"错误前的内容: ...{fixed_json[max(0, je.pos-20):je.pos+20]}")
        
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("🎯 精确JSON修复测试")
    print("=" * 60)
    
    success = test_precise_fix()
    
    if success:
        print("\n🎉 精确修复成功！")
    else:
        print("\n💥 精确修复失败")










