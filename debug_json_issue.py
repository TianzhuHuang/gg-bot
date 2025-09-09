#!/usr/bin/env python3
"""
调试JSON截断问题
"""

import re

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

def analyze_json_issue():
    print("🔍 分析JSON截断问题...")
    
    # 提取JSON部分
    match = re.search(r'\{.*\}', llm_response, re.DOTALL)
    if match:
        json_str = match.group(0)
        print(f"提取的JSON长度: {len(json_str)} 字符")
        
        # 按行分析
        lines = json_str.split('\n')
        print(f"总行数: {len(lines)}")
        
        # 找到第103行附近
        print("\n📋 第100-110行内容:")
        for i in range(99, min(110, len(lines))):
            line_num = i + 1
            line_content = lines[i]
            print(f"{line_num:3d}: {line_content}")
        
        # 检查最后几行
        print(f"\n📋 最后5行内容:")
        for i in range(max(0, len(lines)-5), len(lines)):
            line_num = i + 1
            line_content = lines[i]
            print(f"{line_num:3d}: {line_content}")
        
        # 检查括号平衡
        open_braces = json_str.count('{')
        close_braces = json_str.count('}')
        open_brackets = json_str.count('[')
        close_brackets = json_str.count(']')
        
        print(f"\n🔢 括号统计:")
        print(f"大括号: {open_braces} 开, {close_braces} 闭, 差: {open_braces - close_braces}")
        print(f"中括号: {open_brackets} 开, {close_brackets} 闭, 差: {open_brackets - close_brackets}")
        
        # 找到最后一个完整的对象
        print(f"\n🔍 寻找截断点...")
        last_complete_pos = -1
        for i, char in enumerate(json_str):
            if char == '}':
                # 检查这个}是否是完整的对象结束
                # 简单检查：前面应该有对应的{
                if i > 0 and json_str[i-1] not in ' \t\n':
                    last_complete_pos = i
        
        if last_complete_pos > 0:
            print(f"最后一个完整对象位置: {last_complete_pos}")
            print(f"截断前的内容: ...{json_str[last_complete_pos-50:last_complete_pos+1]}")
            
            # 尝试修复
            truncated_json = json_str[:last_complete_pos+1]
            print(f"\n🔧 尝试修复...")
            print(f"截断后长度: {len(truncated_json)}")
            
            # 补齐缺失的括号
            open_braces_truncated = truncated_json.count('{')
            close_braces_truncated = truncated_json.count('}')
            open_brackets_truncated = truncated_json.count('[')
            close_brackets_truncated = truncated_json.count(']')
            
            missing_braces = open_braces_truncated - close_braces_truncated
            missing_brackets = open_brackets_truncated - close_brackets_truncated
            
            print(f"需要补齐: {missing_braces} 个大括号, {missing_brackets} 个中括号")
            
            # 构建修复后的JSON
            fixed_json = truncated_json
            if missing_brackets > 0:
                fixed_json += ']' * missing_brackets
            if missing_braces > 0:
                fixed_json += '}' * missing_braces
                
            print(f"修复后长度: {len(fixed_json)}")
            print(f"修复后结尾: ...{fixed_json[-50:]}")
            
            return fixed_json
        else:
            print("❌ 无法找到合适的截断点")
            return None
    else:
        print("❌ 无法提取JSON部分")
        return None

if __name__ == "__main__":
    print("=" * 60)
    print("🔧 JSON截断问题调试")
    print("=" * 60)
    
    fixed_json = analyze_json_issue()
    
    if fixed_json:
        print("\n" + "=" * 60)
        print("🧪 测试修复后的JSON...")
        
        try:
            import json
            parsed = json.loads(fixed_json)
            print("✅ 修复成功！JSON可以正常解析")
            print(f"解析结果包含字段: {list(parsed.keys())}")
            if 'itinerary' in parsed:
                print(f"行程天数: {len(parsed['itinerary'])}")
        except Exception as e:
            print(f"❌ 修复失败: {e}")
    else:
        print("❌ 无法修复JSON")










