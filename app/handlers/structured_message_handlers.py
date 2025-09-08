"""
使用结构化LLM服务的消息处理器
避免JSON解析问题，直接使用OpenAI Function Calling
"""
import logging
import re
from typing import Optional, List
from telegram import Update
from telegram.ext import ContextTypes
from telegram.error import BadRequest

from app.services.structured_llm_service import structured_llm_service
from app.services.conversation_memory import conversation_memory
from app.services.plan_storage import plan_storage
from app.services.file_storage import file_storage
from app.services.inline_keyboards import inline_keyboard_service
from app.services.incremental_edit_service import incremental_edit_service
from app.services.state_manager import state_manager
from app.services.langgraph_service import langgraph_service

logger = logging.getLogger(__name__)


class StructuredMessageHandlers:
    """使用结构化LLM服务的消息处理器"""
    
    def __init__(self):
        self.structured_llm_service = structured_llm_service
        self.langgraph_service = langgraph_service

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        user_name = update.effective_user.first_name or "User"
        chat_type = update.effective_chat.type
        
        welcome_message = (
            f"🌍 欢迎 {user_name}！我是你的AI旅行规划助手。\n\n"
            "我可以帮你：\n"
            "• 📋 制定详细的旅行计划\n"
            "• 🗺️ 推荐景点和活动\n"
            "• 🍽️ 推荐当地美食\n"
            "• 🏨 建议住宿和交通\n"
            "• ✈️ 优化行程安排\n\n"
            "请告诉我你想去哪里旅行，或者有什么具体的需求！"
        )
        await update.message.reply_text(welcome_message)

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        help_message = (
            "🤖 *TravelBot 功能说明:*\n\n"
            "*🗺️ 旅行规划:*\n"
            "直接告诉我你的需求，比如：\n"
            "• \"我想去东京旅行5天\"\n"
            "• \"帮我规划一个家庭旅行\"\n"
            "• \"第一天的行程，我想把秋叶原加进去\"\n\n"
            "*💬 其他功能:*\n"
            "/start - 开始使用\n"
            "/help - 显示帮助信息\n"
            "/plans - 查看已保存的行程\n\n"
            "💡 提示：直接发送消息即可开始规划！"
        )
        await update.message.reply_text(help_message, parse_mode="Markdown")

    async def plans_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /plans command - list saved plans"""
        chat_id = update.effective_chat.id
        
        try:
            plans = file_storage.get_chat_plans(chat_id)
            
            if not plans:
                await update.message.reply_text("📝 你还没有保存任何行程。\n\n请告诉我你想去哪里旅行！")
                return
            
            message = "📋 *你的已保存行程:*\n\n"
            for i, plan in enumerate(plans, 1):
                trip_link = f"http://localhost:8000/trip/{plan.id}"
                message += f"{i}. **{plan.title}**\n"
                message += f"   🗺️ {plan.destination}\n"
                message += f"   ⏰ {plan.duration}\n"
                message += f"   🔗 [查看详情]({trip_link})\n\n"
            
            await update.message.reply_text(message, parse_mode="Markdown")
            
        except Exception as e:
            logger.error(f"Error listing plans: {e}")
            await update.message.reply_text("❌ 获取行程列表时出错，请重试。")

    async def handle_text(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle text messages with structured LLM service"""
        message_text = update.message.text
        chat_type = update.effective_chat.type
        chat_id = update.effective_chat.id
        user_name = update.effective_user.first_name or "User"
        
        # Check if bot is mentioned in the message
        bot_mentioned = self._is_bot_mentioned(update, context)
        
        # Only respond if bot is mentioned (except in private chats)
        if chat_type != "private" and not bot_mentioned:
            logger.info(f"Bot not mentioned in {chat_type} chat, ignoring message")
            return
        
        logger.info(f"Received text from {user_name} in {chat_type}: {message_text[:50]}...")
        
        # Store user message in conversation memory
        conversation_memory.add_user_message(
            chat_id=chat_id,
            content=message_text,
            message_type="text",
            user_name=user_name
        )
        
        try:
            # Get conversation history as list of dicts
            conversation_history = []
            recent_messages = conversation_memory.get_conversation_history(chat_id, max_messages=10)
            for msg in recent_messages:
                conversation_history.append({
                    "role": "user" if msg.message_type == "user" else "assistant",
                    "content": msg.content
                })
            
            # Check if this is a travel planning request
            is_travel_planning = await self._detect_travel_planning_intent(message_text)
            
            if is_travel_planning:
                # Use LangGraph for travel planning
                await self._handle_with_langgraph(update, context, message_text, conversation_history)
            else:
                # Handle general conversation
                await self._handle_general_conversation(update, context, message_text, conversation_history)
                
        except Exception as e:
            logger.error(f"Error handling text message: {e}")
            await update.message.reply_text("❌ 处理消息时出错，请重试。")

    async def _handle_with_langgraph(self, update: Update, context: ContextTypes.DEFAULT_TYPE, 
                                   message_text: str, conversation_history: List[dict]):
        """使用 LangGraph 处理旅行规划消息"""
        chat_id = update.effective_chat.id
        
        try:
            # 发送处理中消息
            processing_msg = await update.message.reply_text("🤖 正在使用智能规划系统处理您的请求...")
            
            # 使用 LangGraph 服务处理请求
            natural_response, updated_plan = await self.langgraph_service.process_travel_request(
                user_message=message_text,
                chat_id=chat_id,
                conversation_history=conversation_history
            )
            
            if updated_plan:
                # 生成行程链接
                trip_link = f"http://localhost:8000/trip/{updated_plan.id}"
                
                # 组合响应
                if natural_response:
                    response_with_link = f"{natural_response}\n\n🌐 查看详细行程：\n{trip_link}"
                else:
                    response_with_link = f"✅ 旅行计划已更新！\n\n🌐 查看详细行程：\n{trip_link}"
                
                # 发送响应
                await processing_msg.edit_text(response_with_link)
            else:
                # 发送普通响应
                await processing_msg.edit_text(natural_response)
                
        except Exception as e:
            logger.error(f"LangGraph 处理失败: {e}")
            await processing_msg.edit_text("❌ 智能规划系统处理失败，请重试。")

    async def _handle_new_plan(self, update: Update, context: ContextTypes.DEFAULT_TYPE, 
                              message_text: str, conversation_history: List[dict]):
        """Handle new travel plan creation"""
        chat_id = update.effective_chat.id
        
        try:
            # Show processing message
            processing_msg = await update.message.reply_text("⏳ 正在为你制定旅行计划...")
            
            # Generate structured travel plan with natural response
            natural_response, travel_plan = await self.structured_llm_service.generate_travel_plan_with_response(
                message_text, conversation_history, chat_id
            )
            
            if not travel_plan:
                await processing_msg.edit_text("❌ 生成旅行计划失败，请重试。")
                return
            
            # Create plan state in state manager
            plan_id = state_manager.create_plan_state(travel_plan.model_dump(), chat_id)
            
            # Save to database first (temporarily)
            success = await self._save_plan_to_database(travel_plan, chat_id)
            
            if not success:
                await processing_msg.edit_text("❌ 保存旅行计划失败，请重试。")
                return
            
            # Send natural language response first
            await processing_msg.edit_text(natural_response or "我已经为你制定了一个精彩的旅行计划！")
            
            # Create confirmation keyboard
            from telegram import InlineKeyboardButton, InlineKeyboardMarkup
            keyboard = [
                [InlineKeyboardButton("✅ 确认并保存行程", callback_data=f"confirm_plan_{travel_plan.id}")],
                [InlineKeyboardButton("❌ 重新规划", callback_data="replan")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            # Send confirmation message
            await update.message.reply_text(
                "请确认是否保存这个旅行计划：",
                reply_markup=reply_markup
            )
                
        except Exception as e:
            logger.error(f"Error creating new plan: {e}")
            await update.message.reply_text("❌ 创建旅行计划时出错，请重试。")

    async def _handle_plan_update(self, update: Update, context: ContextTypes.DEFAULT_TYPE,
                                 message_text: str, conversation_history: List[dict]):
        """Handle existing plan update"""
        chat_id = update.effective_chat.id
        
        try:
            # Show processing message
            processing_msg = await update.message.reply_text("⏳ 正在更新你的旅行计划...")
            
            # Get existing plans
            existing_plans = file_storage.get_chat_plans(chat_id)
            
            if not existing_plans:
                await processing_msg.edit_text("❌ 没有找到现有的旅行计划。请先创建一个新计划。")
                return
            
            # Use the most recent plan for update
            latest_plan = existing_plans[0]
            existing_plan = file_storage.get_plan(latest_plan.id)
            
            if not existing_plan:
                await processing_msg.edit_text("❌ 无法加载现有计划，请重试。")
                return
            
            # Use incremental edit service for plan updates
            natural_response, updated_plan = await incremental_edit_service.edit_plan_incrementally(
                message_text, chat_id, conversation_history
            )
            
            if not updated_plan:
                await processing_msg.edit_text(natural_response or "❌ 更新旅行计划失败，请重试。")
                return
            
            # Save updated plan
            success = await self._save_plan_to_database(updated_plan, chat_id)
            
            if success:
                # Send natural response from incremental edit service
                trip_link = f"http://localhost:8000/trip/{updated_plan.id}"
                
                # Combine natural response with trip link
                if natural_response:
                    response_with_link = f"{natural_response}\n\n🌐 查看详细行程：\n{trip_link}"
                else:
                    response_with_link = (
                        f"✅ 旅行计划已成功更新！\n\n"
                        f"📋 更新后的计划：\n"
                        f"• 标题：{updated_plan.title}\n"
                        f"• 目的地：{updated_plan.destination}\n"
                        f"• 天数：{updated_plan.duration}\n\n"
                        f"🌐 查看更新后的行程：\n{trip_link}\n\n"
                        f"你的行程已经按照要求更新了！"
                    )
                
                await processing_msg.edit_text(response_with_link)
            else:
                await processing_msg.edit_text("❌ 保存更新失败，请重试。")
                
        except Exception as e:
            logger.error(f"Error updating plan: {e}")
            await update.message.reply_text("❌ 更新旅行计划时出错，请重试。")

    async def _handle_general_conversation(self, update: Update, context: ContextTypes.DEFAULT_TYPE,
                                         message_text: str, conversation_history: List[dict]):
        """Handle general conversation (non-travel planning)"""
        # For now, just send a simple response
        # In the future, you could integrate with a general LLM service here
        response = (
            "🤖 我主要专注于旅行规划！\n\n"
            "请告诉我：\n"
            "• 你想去哪里旅行？\n"
            "• 有什么具体的旅行需求？\n"
            "• 需要修改现有的旅行计划吗？\n\n"
            "我会为你制定详细的旅行计划！"
        )
        await update.message.reply_text(response)

    async def _detect_travel_planning_intent(self, message_text: str) -> bool:
        """Detect if message is about travel planning"""
        travel_keywords = [
            "旅行", "旅游", "计划", "行程", "景点", "酒店", "机票", "交通",
            "东京", "大阪", "京都", "箱根", "河口湖", "秋叶原", "浅草寺",
            "第一天", "第二天", "加入", "添加", "修改", "更新"
        ]
        
        message_lower = message_text.lower()
        return any(keyword in message_lower for keyword in travel_keywords)

    async def _detect_update_intent(self, message_text: str) -> bool:
        """Detect if message is about updating existing plan"""
        update_keywords = [
            "加入", "添加", "修改", "更新", "第一天", "第二天", "第三天",
            "秋叶原", "浅草寺", "台场", "上野", "新宿", "涩谷"
        ]
        
        message_lower = message_text.lower()
        return any(keyword in message_lower for keyword in update_keywords)

    async def _save_plan_to_database(self, travel_plan, chat_id: int) -> bool:
        """Save travel plan to database"""
        try:
            # Ensure chat_id is set in the travel plan
            travel_plan.chat_id = chat_id
            
            # Save to both storage systems
            # 1. Save to plan_storage (in-memory)
            plan_id = plan_storage.save_plan(travel_plan)
            
            # 2. Save to file_storage (persistent)
            file_success = file_storage.save_plan(travel_plan)
            
            if plan_id and file_success:
                logger.info(f"Successfully saved plan {plan_id} to both storages for chat {chat_id}")
                return True
            else:
                logger.error(f"Failed to save plan for chat {chat_id} - plan_storage: {bool(plan_id)}, file_storage: {file_success}")
                return False
            
        except Exception as e:
            logger.error(f"Error saving plan to database: {e}")
            return False

    def _is_bot_mentioned(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
        """Check if bot is mentioned in the message"""
        if not update.message or not update.message.text:
            return False
        
        # Check for @bot_username mentions
        bot_username = context.bot.username
        if bot_username and f"@{bot_username}" in update.message.text:
            return True
        
        # Check for /start, /help, /plan commands
        command_patterns = [r'^/start', r'^/help', r'^/plan', r'^/plans']
        for pattern in command_patterns:
            if re.match(pattern, update.message.text, re.IGNORECASE):
                return True
        
        return False

    async def error_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle errors"""
        logger.error(f"Update {update} caused error {context.error}")
        
        if update and update.effective_message:
            try:
                await update.effective_message.reply_text(
                    "❌ 抱歉，处理你的消息时出现了错误。请重试。"
                )
            except Exception as e:
                logger.error(f"Failed to send error message: {e}")

    async def handle_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle callback queries from inline keyboards"""
        query = update.callback_query
        await query.answer()
        
        if query.data.startswith("confirm_plan_"):
            plan_id = query.data.replace("confirm_plan_", "")
            await self._confirm_plan(update, context, plan_id)
        elif query.data == "replan":
            await self._replan(update, context)
    
    async def _confirm_plan(self, update: Update, context: ContextTypes.DEFAULT_TYPE, plan_id: str):
        """Confirm the travel plan (already saved)"""
        chat_id = update.effective_chat.id
        
        try:
            # Get the plan from file_storage (it should already be saved)
            travel_plan = file_storage.get_plan(plan_id)
            
            if not travel_plan:
                await update.callback_query.edit_message_text("❌ 找不到旅行计划，请重新创建。")
                return
            
            # Plan is already saved, just show success message
            trip_link = f"http://localhost:8000/trip/{travel_plan.id}"
            
            success_message = (
                f"✅ *旅行计划已成功保存！*\n\n"
                f"📋 **计划详情：**\n"
                f"• 标题：{travel_plan.title}\n"
                f"• 目的地：{travel_plan.destination}\n"
                f"• 天数：{travel_plan.duration}\n"
                f"• 类型：{travel_plan.travel_type}\n"
                f"• 预算：{travel_plan.budget_level}\n\n"
                f"🌐 **查看详细行程：**\n`{trip_link}`\n\n"
                f"你可以随时查看和修改你的行程安排！"
            )
            
            await update.callback_query.edit_message_text(success_message, parse_mode="Markdown")
                
        except Exception as e:
            logger.error(f"Error confirming plan: {e}")
            await update.callback_query.edit_message_text("❌ 确认行程时出错，请重试。")
    
    async def _replan(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle replan request"""
        await update.callback_query.edit_message_text(
            "好的，请重新告诉我你的旅行需求，我会为你制定新的行程方案！"
        )


# Create global instance
structured_message_handlers = StructuredMessageHandlers()
