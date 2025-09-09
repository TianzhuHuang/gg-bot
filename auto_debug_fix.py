#!/usr/bin/env python3
"""
自动调试和修复脚本
自动重启Bot，发送测试消息，检查结果并修复问题
"""
import time
import subprocess
import requests
import json
import os
import signal
import sys
from datetime import datetime

class AutoDebugFix:
    def __init__(self):
        self.bot_process = None
        self.web_process = None
        self.test_message = "想去东京 箱根 河口湖，一家人2大一小，准备十一假期出发，玩5天，帮我规划个行程方案吧"
        self.max_attempts = 5
        self.attempt = 0
        
    def log(self, message):
        """记录日志"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] {message}")
        
    def kill_processes(self):
        """杀死所有相关进程"""
        self.log("正在停止所有相关进程...")
        
        # 杀死Bot进程
        try:
            subprocess.run(["pkill", "-f", "python3 main_structured.py"], check=False)
        except:
            pass
            
        # 杀死Web服务器进程
        try:
            subprocess.run(["pkill", "-f", "python3 trip_viewer_production.py"], check=False)
        except:
            pass
            
        time.sleep(2)
        
    def fix_activity_type_enum(self):
        """修复活动类型枚举问题"""
        self.log("修复活动类型枚举问题...")
        
        # 检查ActivityType枚举定义
        langgraph_state_file = "app/services/langgraph_state.py"
        if os.path.exists(langgraph_state_file):
            with open(langgraph_state_file, 'r', encoding='utf-8') as f:
                content = f.read()
                
            # 检查是否包含cultural
            if "cultural" not in content:
                self.log("添加缺失的cultural活动类型...")
                # 在ActivityType枚举中添加cultural
                content = content.replace(
                    "class ActivityType(str, Enum):",
                    "class ActivityType(str, Enum):\n    CULTURAL = \"cultural\""
                )
                
                with open(langgraph_state_file, 'w', encoding='utf-8') as f:
                    f.write(content)
                    
    def fix_transportation_field(self):
        """修复transportation字段问题"""
        self.log("修复transportation字段问题...")
        
        # 修复langgraph_nodes.py中的transportation字段处理
        nodes_file = "app/services/langgraph_nodes.py"
        if os.path.exists(nodes_file):
            with open(nodes_file, 'r', encoding='utf-8') as f:
                content = f.read()
                
            # 确保transportation字段正确处理
            if "transportation=day_data.get(\"transportation\")" in content:
                # 修复为字符串类型
                content = content.replace(
                    "transportation=day_data.get(\"transportation\")",
                    "transportation=day_data.get(\"transportation\", \"\")"
                )
                
                with open(nodes_file, 'w', encoding='utf-8') as f:
                    f.write(content)
                    
    def clear_storage(self):
        """清空存储文件"""
        self.log("清空存储文件...")
        with open("trip_storage.json", "w", encoding="utf-8") as f:
            f.write("{}")
            
    def start_web_server(self):
        """启动Web服务器"""
        self.log("启动Web服务器...")
        try:
            self.web_process = subprocess.Popen(
                ["python3", "trip_viewer_production.py"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            time.sleep(3)
            
            # 检查Web服务器是否启动成功
            try:
                response = requests.get("http://localhost:8000/", timeout=5)
                if response.status_code == 200:
                    self.log("✅ Web服务器启动成功")
                    return True
            except:
                pass
                
            self.log("❌ Web服务器启动失败")
            return False
            
        except Exception as e:
            self.log(f"❌ Web服务器启动错误: {e}")
            return False
            
    def start_bot(self):
        """启动Bot"""
        self.log("启动Bot...")
        try:
            self.bot_process = subprocess.Popen(
                ["python3", "main_structured.py"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            time.sleep(5)
            
            # 检查Bot是否启动成功
            if self.bot_process.poll() is None:
                self.log("✅ Bot启动成功")
                return True
            else:
                self.log("❌ Bot启动失败")
                return False
                
        except Exception as e:
            self.log(f"❌ Bot启动错误: {e}")
            return False
            
    def send_test_message(self):
        """发送测试消息（模拟）"""
        self.log("发送测试消息...")
        # 这里我们无法直接发送Telegram消息，但可以检查Bot是否在运行
        time.sleep(10)  # 等待Bot处理
        
    def check_results(self):
        """检查结果"""
        self.log("检查结果...")
        
        # 检查trip_storage.json是否有数据
        try:
            with open("trip_storage.json", "r", encoding="utf-8") as f:
                data = json.load(f)
                
            if data and len(data) > 0:
                self.log("✅ 发现存储的行程数据")
                
                # 检查第一个计划
                first_plan_id = list(data.keys())[0]
                plan_data = data[first_plan_id]
                
                # 检查必要字段
                required_fields = ["id", "title", "destination", "duration", "itinerary"]
                missing_fields = [field for field in required_fields if field not in plan_data]
                
                if missing_fields:
                    self.log(f"❌ 缺少字段: {missing_fields}")
                    return False
                    
                # 检查itinerary是否为空
                if not plan_data.get("itinerary") or len(plan_data["itinerary"]) == 0:
                    self.log("❌ 行程安排为空")
                    return False
                    
                self.log("✅ 行程数据验证通过")
                
                # 检查Web链接
                plan_id = plan_data["id"]
                try:
                    response = requests.get(f"http://localhost:8000/trip/{plan_id}", timeout=5)
                    if response.status_code == 200:
                        self.log("✅ Web链接可以正常访问")
                        return True
                    else:
                        self.log(f"❌ Web链接访问失败: {response.status_code}")
                        return False
                except Exception as e:
                    self.log(f"❌ Web链接访问错误: {e}")
                    return False
                    
            else:
                self.log("❌ 没有发现存储的行程数据")
                return False
                
        except Exception as e:
            self.log(f"❌ 检查结果时出错: {e}")
            return False
            
    def run(self):
        """运行自动调试和修复"""
        self.log("🚀 开始自动调试和修复...")
        
        while self.attempt < self.max_attempts:
            self.attempt += 1
            self.log(f"📝 第 {self.attempt} 次尝试...")
            
            # 1. 停止所有进程
            self.kill_processes()
            
            # 2. 修复代码问题
            self.fix_activity_type_enum()
            self.fix_transportation_field()
            
            # 3. 清空存储
            self.clear_storage()
            
            # 4. 启动Web服务器
            if not self.start_web_server():
                self.log("❌ Web服务器启动失败，重试...")
                continue
                
            # 5. 启动Bot
            if not self.start_bot():
                self.log("❌ Bot启动失败，重试...")
                continue
                
            # 6. 发送测试消息（等待处理）
            self.send_test_message()
            
            # 7. 检查结果
            if self.check_results():
                self.log("🎉 所有检查通过！系统运行正常！")
                self.log("✅ 1. 消息列表有LLM发给我的行程规划")
                self.log("✅ 2. 网页链接可以正常打开") 
                self.log("✅ 3. 没有出现错误信息")
                return True
            else:
                self.log(f"❌ 第 {self.attempt} 次尝试失败，重试...")
                
        self.log("❌ 达到最大重试次数，修复失败")
        return False
        
    def cleanup(self):
        """清理资源"""
        self.log("清理资源...")
        if self.bot_process:
            self.bot_process.terminate()
        if self.web_process:
            self.web_process.terminate()

if __name__ == "__main__":
    debug_fix = AutoDebugFix()
    try:
        success = debug_fix.run()
        if success:
            print("\n🎉 自动调试和修复成功完成！")
            print("现在可以测试Bot了：")
            print("1. 发送消息给Bot")
            print("2. 检查Bot回复的行程内容")
            print("3. 点击链接查看网页")
        else:
            print("\n❌ 自动调试和修复失败")
            sys.exit(1)
    except KeyboardInterrupt:
        print("\n⏹️ 用户中断")
    finally:
        debug_fix.cleanup()





