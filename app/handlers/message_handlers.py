import logging
import re
import time
from typing import Optional, List
from telegram import Update
from telegram.ext import ContextTypes
from telegram.error import BadRequest
from app.services.llm_service import LLMService
from app.services.conversation_memory import conversation_memory
from app.services.plan_storage import plan_storage
from app.services.file_storage import file_storage
from app.services.follow_up_questions import follow_up_service
from app.services.inline_keyboards import inline_keyboard_service
from app.services.active_trip_manager import active_trip_manager

logger = logging.getLogger(__name__)


class MessageHandlers:
    def __init__(self):
        self.llm_service = LLMService()

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command with LLM-generated welcome"""
        user_name = update.effective_user.first_name or "User"
        chat_type = update.effective_chat.type
        
        try:
            welcome_message = await self.llm_service.generate_welcome_message(user_name, chat_type)
            await update.message.reply_text(welcome_message)
        except Exception as e:
            logger.error(f"Error in start command: {e}")
            fallback_message = (
                f"🌍 Welcome {user_name}! I'm your AI travel planning assistant. "
                "Let's plan an amazing trip together! ✈️"
            )
            await update.message.reply_text(fallback_message)

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        help_message = (
            "🤖 *TravelBot Commands & Features:*\n\n"
            "*🗺️ Travel Planning:*\n"
            "/plan <details> - Generate structured travel plan\n"
            "/plans - List all your saved plans\n"
            "/viewplan <ID> - View detailed plan\n"
            "/deleteplan <ID> - Delete a plan\n\n"
            "*💬 Conversation:*\n"
            "/start - Welcome message\n"
            "/help - Show this help message\n"
            "/history - View recent conversation\n"
            "/clear - Clear conversation history\n\n"
            "*🎯 I can help with:*\n"
            "📝 Text messages - Share your travel ideas\n"
            "🔗 Links - Send me travel websites or articles\n"
            "📸 Photos - AI-powered image analysis (menus, destinations)\n"
            "👥 Group chats - Collaborative planning\n"
            "📋 Structured plans - Detailed JSON-based itineraries\n\n"
            "*Example:* `/plan 5 days in Tokyo, budget travel, love food and culture`\n\n"
            "I use AI with conversation memory and structured planning!"
        )
        await update.message.reply_text(help_message, parse_mode="Markdown")

    async def history_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show recent conversation history"""
        chat_id = update.effective_chat.id
        user_name = update.effective_user.first_name or "User"
        
        # Get recent context
        recent_context = conversation_memory.get_recent_context(chat_id, max_messages=10)
        
        if recent_context == "No previous conversation history.":
            await update.message.reply_text(
                f"No conversation history found, {user_name}. Start chatting to build our travel planning context!"
            )
        else:
            # Get travel context summary
            travel_context = conversation_memory.get_travel_context_summary(chat_id)
            
            response = f"📋 *Recent Conversation History*\n\n{recent_context}\n\n"
            
            # Add travel context summary if available
            if travel_context["destinations_mentioned"] or travel_context["photos_shared"] > 0:
                response += "🎯 *Travel Context Summary:*\n"
                if travel_context["destinations_mentioned"]:
                    destinations = ", ".join(travel_context["destinations_mentioned"])
                    response += f"• Destinations: {destinations}\n"
                if travel_context["group_size"]:
                    response += f"• Travel type: {travel_context['group_size']}\n"
                if travel_context["photos_shared"] > 0:
                    response += f"• Photos shared: {travel_context['photos_shared']}\n"
                if travel_context["links_shared"] > 0:
                    response += f"• Links shared: {travel_context['links_shared']}\n"
            
            await update.message.reply_text(response, parse_mode="Markdown")

    async def clear_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Clear conversation history"""
        chat_id = update.effective_chat.id
        user_name = update.effective_user.first_name or "User"
        
        conversation_memory.clear_conversation(chat_id)
        
        await update.message.reply_text(
            f"✅ Conversation history cleared, {user_name}! "
            "We can start fresh with your travel planning. What would you like to explore?"
        )

    async def plan_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Generate a structured travel plan"""
        chat_id = update.effective_chat.id
        user_name = update.effective_user.first_name or "User"
        
        # Get user requirements from command arguments
        user_requirements = " ".join(context.args) if context.args else ""
        
        if not user_requirements:
            await update.message.reply_text(
                f"🗺️ To generate a travel plan, please provide some details!\n\n"
                f"Examples:\n"
                f"• `/plan 5 days in Tokyo, budget travel, love food and culture`\n"
                f"• `/plan weekend trip to Paris for couple, moderate budget`\n"
                f"• `/plan family vacation to Thailand, 1 week, beaches and temples`\n\n"
                f"Or just tell me about your travel ideas and I'll create a plan based on our conversation!"
            )
            return
        
        try:
            # Send "generating" message
            generating_msg = await update.message.reply_text(
                f"🎯 Creating your travel plan, {user_name}... This will take a moment! ✈️"
            )
            
            # Build context for plan generation
            plan_context = {
                "chat_id": chat_id,
                "chat_type": update.effective_chat.type,
                "user_name": user_name
            }
            
            # Generate structured travel plan
            travel_plan = await self.llm_service.generate_structured_travel_plan(
                plan_context, user_requirements
            )
            
            # Delete generating message
            await generating_msg.delete()
            
            # Format and send plan summary
            plan_summary = self._format_plan_summary(travel_plan)
            await update.message.reply_text(plan_summary, parse_mode="Markdown")
            
            # Store plan reference in conversation memory
            conversation_memory.add_assistant_message(
                chat_id=chat_id,
                content=f"Generated travel plan: {travel_plan.title} (ID: {travel_plan.id})",
                message_type="plan_generation",
                metadata={"plan_id": travel_plan.id}
            )
            
        except Exception as e:
            logger.error(f"Error generating travel plan: {e}")
            await update.message.reply_text(
                f"Sorry {user_name}, I encountered an issue generating your travel plan. "
                "Please try again or provide more specific details about your trip!"
            )

    async def plans_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """List all saved travel plans for this chat"""
        chat_id = update.effective_chat.id
        user_name = update.effective_user.first_name or "User"
        
        # Get all plans for this chat
        plans = plan_storage.get_chat_plans(chat_id)
        
        if not plans:
            await update.message.reply_text(
                f"📋 No travel plans found, {user_name}!\n\n"
                f"Create your first plan with `/plan <your travel ideas>`\n"
                f"Example: `/plan 3 days in Rome, budget travel`"
            )
            return
        
        # Format plans list
        response = f"📋 *Your Travel Plans* ({len(plans)} total)\n\n"
        
        for i, plan in enumerate(plans, 1):
            created_date = plan.created_at.strftime("%b %d")
            response += (
                f"{i}. *{plan.title}*\n"
                f"   📍 {plan.destination} • ⏱️ {plan.duration}\n"
                f"   💰 {plan.budget_level.value} • 👥 {plan.travel_type.value}\n"
                f"   📅 Created {created_date} • 🆔 `{plan.id}`\n\n"
            )
        
        response += f"Use `/viewplan <ID>` to see full details of any plan!"
        
        await update.message.reply_text(response, parse_mode="Markdown")

    async def viewplan_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """View detailed travel plan by ID"""
        chat_id = update.effective_chat.id
        user_name = update.effective_user.first_name or "User"
        
        if not context.args:
            await update.message.reply_text(
                f"Please specify a plan ID!\n\n"
                f"Usage: `/viewplan <plan_id>`\n"
                f"Use `/plans` to see all your plan IDs."
            )
            return
        
        plan_id = context.args[0]
        travel_plan = plan_storage.get_plan(plan_id)
        
        if not travel_plan or travel_plan.chat_id != chat_id:
            await update.message.reply_text(
                f"Plan `{plan_id}` not found or doesn't belong to this chat.\n"
                f"Use `/plans` to see your available plans."
            )
            return
        
        # Format detailed plan
        detailed_plan = self._format_detailed_plan(travel_plan)
        
        # Split long messages if needed
        if len(detailed_plan) > 4000:
            parts = self._split_long_message(detailed_plan)
            for part in parts:
                await update.message.reply_text(part, parse_mode="Markdown")
        else:
            await update.message.reply_text(detailed_plan, parse_mode="Markdown")

    async def deleteplan_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Delete a travel plan"""
        chat_id = update.effective_chat.id
        user_name = update.effective_user.first_name or "User"
        
        if not context.args:
            await update.message.reply_text(
                f"Please specify a plan ID to delete!\n\n"
                f"Usage: `/deleteplan <plan_id>`\n"
                f"Use `/plans` to see all your plan IDs."
            )
            return
        
        plan_id = context.args[0]
        travel_plan = plan_storage.get_plan(plan_id)
        
        if not travel_plan or travel_plan.chat_id != chat_id:
            await update.message.reply_text(
                f"Plan `{plan_id}` not found or doesn't belong to this chat."
            )
            return
        
        # Delete the plan
        success = plan_storage.delete_plan(plan_id, chat_id)
        
        if success:
            await update.message.reply_text(
                f"✅ Deleted travel plan: *{travel_plan.title}*\n"
                f"Plan ID: `{plan_id}`",
                parse_mode="Markdown"
            )
        else:
            await update.message.reply_text(
                f"❌ Failed to delete plan `{plan_id}`. Please try again."
            )

    def _format_plan_summary(self, plan) -> str:
        """Format travel plan summary for display"""
        summary = f"🎯 *{plan.title}*\n\n"
        summary += f"📍 *Destination:* {plan.destination}\n"
        summary += f"⏱️ *Duration:* {plan.duration}\n"
        summary += f"👥 *Travel Type:* {plan.travel_type.value.title()}\n"
        summary += f"💰 *Budget Level:* {plan.budget_level.value.title()}\n"
        summary += f"🆔 *Plan ID:* `{plan.id}`\n\n"
        
        summary += f"*Overview:*\n{plan.overview}\n\n"
        
        summary += f"*Budget Estimate:* {plan.total_budget_estimate}\n\n"
        
        # Add first day preview
        if plan.itinerary:
            first_day = plan.itinerary[0]
            # Handle both dict and Pydantic model formats
            if hasattr(first_day, 'theme'):
                theme = first_day.theme or 'Activities'
                activities = first_day.activities or []
            else:
                theme = first_day.get('theme', 'Activities')
                activities = first_day.get('activities', [])
            
            summary += f"*Day 1 Preview - {theme}:*\n"
            
            for i, activity in enumerate(activities[:2], 1):  # Show first 2 activities
                if hasattr(activity, 'name'):
                    activity_name = activity.name or 'Activity'
                    activity_duration = activity.duration or 'TBD'
                else:
                    activity_name = activity.get('name', 'Activity')
                    activity_duration = activity.get('duration', 'TBD')
                    
                summary += f"{i}. {activity_name} ({activity_duration})\n"
                
            if len(activities) > 2:
                summary += f"... and {len(activities) - 2} more activities\n"
            summary += "\n"
        
        summary += f"📋 Use `/viewplan {plan.id}` for complete details\n"
        summary += f"📚 Use `/plans` to see all your plans"
        
        return summary

    def _format_detailed_plan(self, plan) -> str:
        """Format detailed travel plan for display"""
        details = f"🗺️ *{plan.title}*\n"
        details += f"_Plan ID: {plan.id} | Created by {plan.created_by}_\n\n"
        
        details += f"📍 *Destination:* {plan.destination}\n"
        details += f"⏱️ *Duration:* {plan.duration}\n"
        details += f"👥 *Type:* {plan.travel_type.value.title()} ({plan.group_size} people)\n"
        details += f"💰 *Budget:* {plan.budget_level.value.title()} - {plan.total_budget_estimate}\n\n"
        
        details += f"*📖 Overview:*\n{plan.overview}\n\n"
        
        # Accommodations
        if plan.accommodations:
            details += "*🏨 Accommodations:*\n"
            for acc in plan.accommodations[:2]:  # Show first 2
                if hasattr(acc, 'name'):
                    acc_name = acc.name or 'Hotel'
                    acc_type = acc.type or 'hotel'
                    acc_location = acc.location or 'TBD'
                    acc_price = acc.price_range or 'TBD'
                else:
                    acc_name = acc.get('name', 'Hotel')
                    acc_type = acc.get('type', 'hotel')
                    acc_location = acc.get('location', 'TBD')
                    acc_price = acc.get('price_range', 'TBD')
                    
                details += f"• *{acc_name}* ({acc_type})\n"
                details += f"  📍 {acc_location} | 💰 {acc_price}\n"
            details += "\n"
        
        # Itinerary preview
        if plan.itinerary:
            details += "*📅 Itinerary Highlights:*\n"
            for day in plan.itinerary[:3]:  # Show first 3 days
                if hasattr(day, 'day'):
                    day_num = day.day or '?'
                    day_theme = day.theme or 'Activities'
                    activities = day.activities or []
                    daily_cost = day.estimated_cost or 'TBD'
                else:
                    day_num = day.get('day', '?')
                    day_theme = day.get('theme', 'Activities')
                    activities = day.get('activities', [])
                    daily_cost = day.get('estimated_cost', 'TBD')
                
                details += f"*Day {day_num}:* {day_theme}\n"
                
                for activity in activities[:2]:  # Show first 2 activities per day
                    if hasattr(activity, 'name'):
                        activity_name = activity.name or 'Activity'
                        activity_cost = activity.cost or 'TBD'
                    else:
                        activity_name = activity.get('name', 'Activity')
                        activity_cost = activity.get('cost', 'TBD')
                        
                    details += f"• {activity_name} ({activity_cost})\n"
                    
                details += f"💰 Daily estimate: {daily_cost}\n\n"
        
        # Packing and tips
        if plan.packing_list:
            details += "*🎒 Packing Essentials:*\n"
            for item in plan.packing_list[:5]:  # Show first 5 items
                details += f"• {item}\n"
            details += "\n"
        
        if plan.local_tips:
            details += "*💡 Local Tips:*\n"
            for tip in plan.local_tips[:3]:  # Show first 3 tips
                details += f"• {tip}\n"
        
        return details

    def _split_long_message(self, message: str, max_length: int = 4000) -> List[str]:
        """Split long message into multiple parts"""
        if len(message) <= max_length:
            return [message]
        
        parts = []
        current_part = ""
        
        for line in message.split('\n'):
            if len(current_part) + len(line) + 1 > max_length:
                if current_part:
                    parts.append(current_part.strip())
                current_part = line + '\n'
            else:
                current_part += line + '\n'
        
        if current_part:
            parts.append(current_part.strip())
        
        return parts

    async def handle_callback_query(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle inline keyboard button presses"""
        query = update.callback_query
        await query.answer()  # Answer the callback query
        
        try:
            # Parse callback data
            callback_data = inline_keyboard_service.parse_callback_data(query.data)
            action = callback_data.get("action", "")
            value = callback_data.get("value", "")
            
            user_name = update.effective_user.first_name or "User"
            chat_id = update.effective_chat.id
            
            # Format user's choice as natural text
            user_choice = inline_keyboard_service.format_user_answer(action, value)
            
            # Store user's selection in conversation memory
            conversation_memory.add_user_message(
                chat_id=chat_id,
                content=user_choice,
                message_type="button_selection",
                user_name=user_name,
                metadata={"action": action, "value": value}
            )
            
            # Handle different callback actions
            if action == "plan":
                # User wants to generate a plan
                await self._handle_generate_plan_callback(query, context, user_name, chat_id)
                
            elif action == "more":
                # User wants more information
                await self._handle_more_info_callback(query, context, user_name, chat_id)
                
            elif action in ["dest", "dur", "budg", "grp", "int", "date", "flight", "airline", "airport", "time"]:
                # User answered a specific question
                await self._handle_question_answer_callback(
                    query, context, action, value, user_choice, user_name, chat_id
                )
                
            elif action == "flight_choice":
                # User selected a flight option
                await self._handle_flight_choice_callback(
                    query, context, value, user_choice, user_name, chat_id
                )
            
            elif action == "quick_flight":
                # User clicked quick flight search button
                await self._handle_quick_flight_callback(
                    query, context, user_name, chat_id
                )
            
            elif action == "book_hotel":
                # User clicked book hotel button
                await self._handle_book_hotel_callback(
                    query, context, user_name, chat_id
                )
            
            elif action == "weather":
                # User clicked weather button
                await self._handle_weather_callback(
                    query, context, user_name, chat_id
                )
            
            elif action == "share_loc":
                # User clicked share location button
                await self._handle_share_location_callback(
                    query, context, user_name, chat_id
                )
            
            elif (query.data.startswith("confirm_plan_") or query.data.startswith("cancel_plan_") or 
                  query.data.startswith("add_to_existing_") or query.data.startswith("create_new_")):
                # User clicked plan confirmation button
                await self._handle_plan_confirmation(update, context)
                return  # Don't remove keyboard for confirmation buttons
            
            # Try to remove the inline keyboard (optional)
            try:
                await query.edit_message_reply_markup(reply_markup=None)
            except BadRequest:
                pass  # Message too old or already modified
                
        except Exception as e:
            logger.error(f"Error handling callback query: {e}")
            await query.edit_message_text("Sorry, something went wrong processing your selection.")

    async def _handle_generate_plan_callback(
        self, 
        query, 
        context: ContextTypes.DEFAULT_TYPE, 
        user_name: str, 
        chat_id: int
    ):
        """Handle generate plan button press"""
        
        # Update the message to show we're working
        await query.edit_message_text("🎯 *Generating your travel plan...* ✈️", parse_mode="Markdown")
        
        try:
            # Build context for plan generation
            plan_context = {
                "chat_id": chat_id,
                "chat_type": query.message.chat.type,
                "user_name": user_name
            }
            
            # Generate travel plan based on conversation history
            travel_plan = await self.llm_service.generate_structured_travel_plan(
                plan_context, "Generate plan based on our conversation"
            )
            
            # Format and send plan summary
            plan_summary = self._format_plan_summary(travel_plan)
            await query.edit_message_text(plan_summary, parse_mode="Markdown")
            
            # Store plan reference in conversation memory
            conversation_memory.add_assistant_message(
                chat_id=chat_id,
                content=f"Generated travel plan: {travel_plan.title} (ID: {travel_plan.id})",
                message_type="plan_generation",
                metadata={"plan_id": travel_plan.id}
            )
            
        except Exception as e:
            logger.error(f"Error generating plan from callback: {e}")
            await query.edit_message_text(
                f"Sorry {user_name}, I encountered an issue generating your travel plan. "
                "Please try the `/plan` command with more details!"
            )

    async def _handle_more_info_callback(
        self, 
        query, 
        context: ContextTypes.DEFAULT_TYPE, 
        user_name: str, 
        chat_id: int
    ):
        """Handle more info button press"""
        
        try:
            # Build context for response generation
            llm_context = {
                "chat_id": chat_id,
                "chat_type": query.message.chat.type,
                "user_name": user_name
            }
            
            # Generate helpful travel information based on conversation
            response = await self.llm_service.generate_travel_response_without_followup(
                "Tell me more helpful travel information", llm_context, "text"
            )
            
            await query.edit_message_text(response, parse_mode="Markdown")
            
        except Exception as e:
            logger.error(f"Error generating more info: {e}")
            await query.edit_message_text(
                f"Here are some general travel tips, {user_name}! Feel free to ask me about destinations, "
                "budgets, activities, or anything else travel-related. I'm here to help! 🌍✈️"
            )

    async def _handle_question_answer_callback(
        self, 
        query, 
        context: ContextTypes.DEFAULT_TYPE, 
        action: str, 
        value: str, 
        user_choice: str,
        user_name: str, 
        chat_id: int
    ):
        """Handle specific question answer button press"""
        
        try:
            # Build context for response generation
            llm_context = {
                "chat_id": chat_id,
                "chat_type": query.message.chat.type,
                "user_name": user_name
            }
            
            # Generate response acknowledging the user's choice
            acknowledgment_prompt = f"User selected: {user_choice}. Acknowledge this and provide helpful follow-up."
            
            response = await self.llm_service.generate_travel_response_without_followup(
                acknowledgment_prompt, llm_context, "text"
            )
            
            await query.edit_message_text(
                f"Great choice! {response}", 
                parse_mode="Markdown"
            )
            
            # Generate new follow-up questions based on this answer
            questions_data = await follow_up_service.generate_structured_follow_up_questions(
                user_choice, response, llm_context, max_questions=2
            )
            
            # Send new inline keyboard if we have more questions
            if questions_data:
                keyboard = inline_keyboard_service.create_follow_up_keyboard(
                    questions_data, chat_id, llm_context
                )
                
                if keyboard:
                    follow_up_text = "💡 *What else would help me plan your trip?*"
                    await context.bot.send_message(
                        chat_id=chat_id,
                        text=follow_up_text,
                        reply_markup=keyboard,
                        parse_mode="Markdown"
                    )
                    
        except Exception as e:
            logger.error(f"Error handling question answer: {e}")
            await query.edit_message_text(
                f"Thanks for your choice, {user_name}! Feel free to tell me more about your travel plans."
            )

    async def handle_text(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle text messages with improved intent detection and confirmation flow"""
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
        
        # Check if message contains URLs
        urls = re.findall(
            r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+',
            message_text
        )
        
        logger.info(f"Received text from {user_name} in {chat_type}: {message_text[:50]}...")
        
        # Determine message type
        message_type = "link" if urls else "text"
        
        # Store user message in conversation memory
        conversation_memory.add_user_message(
            chat_id=chat_id,
            content=message_text,
            message_type=message_type,
            user_name=user_name,
            metadata={"urls": urls} if urls else None
        )
        
        # Build context for LLM
        llm_context = {
            "chat_type": chat_type,
            "chat_id": chat_id,
            "user_name": user_name,
            "urls": urls
        }
        
        try:
            # Step 1: Check if this is travel planning related
            is_travel_planning = await self._detect_travel_planning_intent(message_text, llm_context)
            
            if is_travel_planning:
                # Step 2: Get current active trip and determine action
                current_active_trip = active_trip_manager.get_active_trip(chat_id)
                should_create_new, reason = active_trip_manager.should_create_new_trip(message_text, current_active_trip)
                
                # Step 3: Handle destination conflict confirmation
                if not should_create_new and "目的地差异过大" in reason:
                    # Send LLM response first
                    response = await self.llm_service.generate_travel_response_without_followup(
                        message_text, llm_context, message_type
                    )
                    await update.message.reply_text(response, parse_mode="Markdown")
                    
                    # Ask for confirmation about destination conflict
                    confirmation_keyboard = self._create_destination_conflict_keyboard(chat_id)
                    await update.message.reply_text(
                        f"👉 {reason}\n\n"
                        "要把新目的地加入现有行程吗？还是新建一个新的行程？",
                        reply_markup=confirmation_keyboard,
                        parse_mode="Markdown"
                    )
                    return
                
                # Step 4: Generate LLM response with active trip context
                if current_active_trip:
                    # Include current trip context in the prompt
                    trip_context = f"当前活跃行程：{current_active_trip.title} - {current_active_trip.destination}"
                    enhanced_message = f"{message_text}\n\n{trip_context}"
                else:
                    enhanced_message = message_text
                
                response = await self.llm_service.generate_travel_response_without_followup(
                    enhanced_message, llm_context, message_type
                )
                
                # Step 5: Check if this response needs confirmation for plan updates
                needs_confirmation = await self._needs_plan_confirmation(message_text, response, llm_context)
                
                if needs_confirmation:
                    # Send LLM response first
                    await update.message.reply_text(response, parse_mode="Markdown")
                    
                    # Then ask for confirmation with active trip context
                    if should_create_new:
                        confirmation_text = "📝 *是否创建新的行程？*"
                    else:
                        confirmation_text = "📝 *是否將此行程更新寫入您的活跃行程？*"
                    
                    confirmation_keyboard = self._create_confirmation_keyboard(chat_id)
                    await update.message.reply_text(
                        confirmation_text,
                        reply_markup=confirmation_keyboard,
                        parse_mode="Markdown"
                    )
                else:
                    # Regular travel planning response without confirmation
                    await update.message.reply_text(response, parse_mode="Markdown")
            else:
                # Step 4: Regular conversation (non-travel planning)
                # Generate structured follow-up questions for inline keyboards
                questions_data = await follow_up_service.generate_structured_follow_up_questions(
                    message_text, response, llm_context, max_questions=3
                )
                
                # Create and send inline keyboard if we have questions
                if questions_data:
                    keyboard = inline_keyboard_service.create_follow_up_keyboard(
                        questions_data, chat_id, llm_context
                    )
                    
                    if keyboard:
                        if response and response.strip():
                            await update.message.reply_text(response, parse_mode="Markdown")
                            follow_up_text = "💡 *你更倾向哪个方案？*"
                            await update.message.reply_text(
                                follow_up_text,
                                reply_markup=keyboard,
                                parse_mode="Markdown"
                            )
                        else:
                            follow_up_text = "💡 *你更倾向哪个方案？*"
                            await update.message.reply_text(
                                follow_up_text,
                                reply_markup=keyboard,
                                parse_mode="Markdown"
                            )
                else:
                    # No follow-up questions, send regular response
                    if response and response.strip():
                        await update.message.reply_text(response, parse_mode="Markdown")
                    else:
                        await update.message.reply_text(
                            "🤔 我不太确定您想要什么帮助。请告诉我您需要什么，我会尽力协助您！"
                        )
            
        except Exception as e:
            logger.error(f"Error handling text message: {e}")
            fallback_response = (
                f"Thanks for sharing, {user_name}! I'm excited to help you plan an amazing trip. "
                "Could you tell me more about what you have in mind?"
            )
            await update.message.reply_text(fallback_response)

    async def handle_photo(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle photo messages with AI vision analysis"""
        user_name = update.effective_user.first_name or "User"
        chat_type = update.effective_chat.type
        chat_id = update.effective_chat.id
        
        # Get photo info
        photo = update.message.photo[-1]  # Get the highest resolution photo
        caption = update.message.caption or ""
        
        logger.info(f"Received photo from {user_name} in {chat_type}")
        
        # Store user message in conversation memory
        conversation_memory.add_user_message(
            chat_id=chat_id,
            content=caption,
            message_type="photo",
            user_name=user_name,
            metadata={"photo_file_id": photo.file_id}
        )
        
        # Build context for LLM
        llm_context = {
            "chat_type": chat_type,
            "chat_id": chat_id,
            "user_name": user_name,
            "caption": caption
        }
        
        try:
            # Send "analyzing" message first
            analyzing_msg = await update.message.reply_text(
                f"📸 Analyzing your photo, {user_name}... This might take a moment!"
            )
            
            # Analyze photo with OpenAI Vision
            response = await self.llm_service.analyze_photo(
                context.bot, photo, caption, llm_context
            )
            
            # Store assistant response
            conversation_memory.add_assistant_message(
                chat_id=chat_id,
                content=response,
                message_type="photo_analysis"
            )
            
            # Delete the "analyzing" message and send the result
            await analyzing_msg.delete()
            await update.message.reply_text(response, parse_mode="Markdown")
            
        except Exception as e:
            logger.error(f"Error handling photo message: {e}")
            fallback_response = (
                f"Beautiful photo, {user_name}! 📸 This looks like an amazing destination. "
                "What kind of activities are you interested in there?"
            )
            await update.message.reply_text(fallback_response)

    async def handle_image_document(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle image files sent as documents with AI vision analysis"""
        user_name = update.effective_user.first_name or "User"
        chat_type = update.effective_chat.type
        chat_id = update.effective_chat.id
        document = update.message.document
        
        logger.info(f"Received image document from {user_name} in {chat_type}: {document.file_name}")
        
        # Check if it's an image file
        if not document.mime_type or not document.mime_type.startswith('image/'):
            await update.message.reply_text(
                f"Thanks for the file, {user_name}! However, I can only analyze image files. "
                "Please send photos or image documents for visual analysis."
            )
            return
        
        # Store user message in conversation memory
        conversation_memory.add_user_message(
            chat_id=chat_id,
            content=f"Document: {document.file_name}",
            message_type="document",
            user_name=user_name,
            metadata={
                "file_id": document.file_id,
                "filename": document.file_name,
                "mime_type": document.mime_type
            }
        )
        
        # Build context for LLM  
        llm_context = {
            "chat_type": chat_type,
            "chat_id": chat_id,
            "user_name": user_name,
            "filename": document.file_name
        }
        
        try:
            # Send "analyzing" message first
            analyzing_msg = await update.message.reply_text(
                f"🖼️ Analyzing your image document, {user_name}... This might take a moment!"
            )
            
            # Create a pseudo photo object for document analysis
            # We'll download the document directly
            file = await context.bot.get_file(document.file_id)
            file_bytes = await file.download_as_bytearray()
            
            # Use the same photo analysis but with document download
            response = await self.llm_service.analyze_document_image(
                file_bytes, document.file_name, llm_context
            )
            
            # Store assistant response
            conversation_memory.add_assistant_message(
                chat_id=chat_id,
                content=response,
                message_type="document_analysis"
            )
            
            # Delete the "analyzing" message and send the result
            await analyzing_msg.delete()
            await update.message.reply_text(response, parse_mode="Markdown")
            
        except Exception as e:
            logger.error(f"Error handling image document: {e}")
            fallback_response = (
                f"Thanks for the image, {user_name}! 🖼️ "
                "This will help me understand your travel preferences better!"
            )
            await update.message.reply_text(fallback_response)

    async def error_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle errors"""
        logger.error(f"Update {update} caused error {context.error}")
        
        # Try to send a user-friendly error message
        if update and update.effective_message:
            try:
                await update.effective_message.reply_text(
                    "Sorry, I encountered an issue processing your request. "
                    "Please try again or contact support if the problem persists."
                )
            except Exception as e:
                logger.error(f"Failed to send error message: {e}")

    async def _handle_flight_choice_callback(
        self, 
        query, 
        context: ContextTypes.DEFAULT_TYPE, 
        value: str, 
        user_choice: str,
        user_name: str, 
        chat_id: int
    ):
        """Handle flight option selection callback"""
        
        try:
            # Build context for response generation
            llm_context = {
                "chat_id": chat_id,
                "chat_type": query.message.chat.type,
                "user_name": user_name
            }
            
            # Send notification in group chats
            if query.message.chat.type in ["group", "supergroup"]:
                notification_text = f"👤 用户 {user_name} 选择了 {value}"
                await query.message.reply_text(notification_text)
            
            if value == "都不满意":
                # User is not satisfied with any option
                response = await self.llm_service.generate_travel_response_without_followup(
                    "用户选择了'都不满意'，请提供其他航班选择或建议", llm_context, "text"
                )
                
                await query.edit_message_text(
                    f"我理解您对当前方案不满意，{user_name}！{response}", 
                    parse_mode="Markdown"
                )
            else:
                # User selected a specific flight option - parse and store flight info
                await self._parse_and_store_flight_info(query, value, user_choice, chat_id, user_name)
                
                # User selected a specific flight option
                response = await self.llm_service.generate_travel_response_without_followup(
                    f"用户选择了{value}，请提供该方案的详细信息、预订建议和后续步骤", llm_context, "text"
                )
                
                await query.edit_message_text(
                    f"很好的选择！您选择了{value}。{response}", 
                    parse_mode="Markdown"
                )
            
            # Generate new follow-up questions based on this choice
            questions_data = await follow_up_service.generate_structured_follow_up_questions(
                user_choice, f"User selected {value}", llm_context, max_questions=2
            )
            
            # Send new inline keyboard if we have more questions
            if questions_data:
                keyboard = inline_keyboard_service.create_follow_up_keyboard(
                    questions_data, chat_id, llm_context
                )
                
                if keyboard:
                    follow_up_text = "💡 *还有什么可以帮助您完善旅行计划？*"
                    await context.bot.send_message(
                        chat_id=chat_id,
                        text=follow_up_text,
                        reply_markup=keyboard,
                        parse_mode="Markdown"
                    )
                    
        except Exception as e:
            logger.error(f"Error handling flight choice: {e}")
            await query.edit_message_text(
                f"谢谢您的选择，{user_name}！如果您需要更多帮助，请随时告诉我。"
            )

    async def _handle_quick_flight_callback(
        self, 
        query, 
        context: ContextTypes.DEFAULT_TYPE, 
        user_name: str, 
        chat_id: int
    ):
        """Handle quick flight search button"""
        try:
            await query.edit_message_text(
                f"✈️ 好的，{user_name}！我来帮您快速查询航班。\n\n"
                "请告诉我：\n"
                "1. 出发城市和目的地\n"
                "2. 出发日期\n"
                "3. 是否往返（如果是，请提供返程日期）\n\n"
                "例如：'上海到纽约，10月1号出发，10月5号返回'"
            )
        except Exception as e:
            logger.error(f"Error handling quick flight callback: {e}")

    async def _handle_book_hotel_callback(
        self, 
        query, 
        context: ContextTypes.DEFAULT_TYPE, 
        user_name: str, 
        chat_id: int
    ):
        """Handle book hotel button"""
        try:
            await query.edit_message_text(
                f"🏨 好的，{user_name}！我来帮您预订酒店。\n\n"
                "请告诉我：\n"
                "1. 目的地城市\n"
                "2. 入住和退房日期\n"
                "3. 房间数量和客人数量\n"
                "4. 预算范围（可选）\n\n"
                "例如：'纽约，10月1号到10月5号，2个房间，4个客人'"
            )
        except Exception as e:
            logger.error(f"Error handling book hotel callback: {e}")

    async def _handle_weather_callback(
        self, 
        query, 
        context: ContextTypes.DEFAULT_TYPE, 
        user_name: str, 
        chat_id: int
    ):
        """Handle weather button"""
        try:
            await query.edit_message_text(
                f"🌤️ 好的，{user_name}！我来帮您查看天气信息。\n\n"
                "请告诉我：\n"
                "1. 您想查询哪个城市的天气？\n"
                "2. 需要查看哪几天的天气？（可选）\n\n"
                "例如：'纽约的天气' 或 '东京10月1号到10月5号的天气'"
            )
        except Exception as e:
            logger.error(f"Error handling weather callback: {e}")

    async def _handle_share_location_callback(
        self, 
        query, 
        context: ContextTypes.DEFAULT_TYPE, 
        user_name: str, 
        chat_id: int
    ):
        """Handle share location button"""
        try:
            await query.edit_message_text(
                f"📍 好的，{user_name}！\n\n"
                "请分享您的位置，这样我可以：\n"
                "• 为您推荐附近的景点和餐厅\n"
                "• 提供当地的交通信息\n"
                "• 查看您当前位置的天气\n"
                "• 规划从您当前位置出发的路线\n\n"
                "请点击Telegram的'分享位置'按钮发送您的位置。"
            )
        except Exception as e:
            logger.error(f"Error handling share location callback: {e}")

    async def _send_hotel_response_with_media(
        self, 
        update: Update, 
        response: str, 
        message_text: str, 
        chat_id: int
    ):
        """Send hotel response with hotel image"""
        try:
            # Extract destination from message
            destination = self._extract_destination_from_message(message_text)
            
            if destination:
                # Get hotel media URLs for the destination
                hotel_media_urls = self.llm_service.get_hotel_media_urls_for_destination(destination)
                
                # Send text response first
                await update.message.reply_text(response, parse_mode="Markdown")
                
                # Send hotel image
                await self.llm_service.send_media_with_text(
                    bot=update.get_bot(),
                    chat_id=chat_id,
                    text="",  # No additional text
                    media_type="photo",
                    media_url=hotel_media_urls.get("photo"),
                    caption=f"🏨 *{destination}的精选酒店* - 为您推荐优质住宿！",
                    parse_mode="Markdown"
                )
            else:
                # Fallback to regular text response
                await update.message.reply_text(response, parse_mode="Markdown")
                
        except Exception as e:
            logger.error(f"Error sending hotel response with media: {e}")
            # Fallback to regular text response
            await update.message.reply_text(response, parse_mode="Markdown")

    def _extract_destination_from_message(self, message_text: str) -> str:
        """Extract destination from message text"""
        message_lower = message_text.lower()
        
        # Map of destination keywords to normalized names
        destination_map = {
            "东京": "tokyo",
            "tokyo": "tokyo",
            "纽约": "new_york", 
            "new york": "new_york",
            "巴黎": "paris",
            "paris": "paris",
            "伦敦": "london",
            "london": "london",
            "大阪": "osaka",
            "osaka": "osaka",
            "京都": "kyoto",
            "kyoto": "kyoto",
            "首尔": "seoul",
            "seoul": "seoul",
            "新加坡": "singapore",
            "singapore": "singapore"
        }
        
        for keyword, normalized_name in destination_map.items():
            if keyword in message_lower:
                return normalized_name
        
        return None

    def _is_bot_mentioned(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
        """
        Check if the bot is mentioned in the message
        
        Args:
            update: Telegram update object
            context: Bot context
            
        Returns:
            bool: True if bot is mentioned, False otherwise
        """
        try:
            message = update.message
            if not message:
                return False
            
            # Check for @mentions in the message text
            if message.text:
                # Get bot username
                bot_username = context.bot.username
                if bot_username:
                    # Check for @bot_username in the message
                    if f"@{bot_username}" in message.text:
                        return True
                
                # Check for @all or @everyone (common group mentions)
                if "@all" in message.text.lower() or "@everyone" in message.text.lower():
                    return True
            
            # Check for entities (mentions, hashtags, etc.)
            if message.entities:
                for entity in message.entities:
                    if entity.type == "mention":
                        # Extract the mentioned username
                        mentioned_username = message.text[entity.offset:entity.offset + entity.length]
                        if mentioned_username == f"@{context.bot.username}":
                            return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error checking bot mention: {e}")
            return False
    
    async def _detect_travel_planning_intent(self, message_text: str, llm_context: dict) -> bool:
        """Detect if the message is related to travel planning"""
        try:
            # Use LLM to detect travel planning intent
            intent_prompt = f"""
請分析以下用戶消息是否與旅行規劃相關：

用戶消息：{message_text}

請判斷是否包含以下旅行規劃相關內容：
1. 目的地提及（如：去東京、到巴黎、visit Tokyo等）
2. 時間參考（如：3天、5天、weekend trip等）
3. 規劃動詞（如：規劃、計劃、plan、organize等）
4. 旅行元素（如：行程、景點、酒店、機票、itinerary等）
5. 旅行相關問題（如：什麼時候、怎麼去、住哪裡等）

如果包含任何上述內容，請回答 "YES"，否則回答 "NO"。

只回答 YES 或 NO。
"""
            
            response = await self.llm_service.generate_travel_response(intent_prompt, llm_context)
            return "YES" in response.upper()
            
        except Exception as e:
            logger.error(f"Error detecting travel planning intent: {e}")
            # Fallback to keyword detection
            travel_keywords = [
                "旅行", "旅游", "計劃", "規劃", "行程", "景點", "酒店", "機票", "住宿",
                "travel", "trip", "plan", "itinerary", "hotel", "flight", "destination",
                "去", "到", "visit", "go to", "3天", "5天", "days", "weekend"
            ]
            return any(keyword in message_text.lower() for keyword in travel_keywords)
    
    async def _needs_plan_confirmation(self, message_text: str, response: str, llm_context: dict) -> bool:
        """Check if this message needs plan confirmation"""
        try:
            # Use LLM to detect if this is a plan update that needs confirmation
            confirmation_prompt = f"""
請分析以下對話是否包含需要確認寫入行程單的內容：

用戶消息：{message_text}
Bot回復：{response}

需要確認的情況包括：
1. 酒店推薦或預訂
2. 機票推薦或預訂
3. 景點推薦或行程安排
4. 整個行程的調整或更新
5. 具體的行程細節（時間、地點、活動等）

如果包含上述任何內容，請回答 "YES"，否則回答 "NO"。

只回答 YES 或 NO。
"""
            
            confirmation_response = await self.llm_service.generate_travel_response(confirmation_prompt, llm_context)
            return "YES" in confirmation_response.upper()
            
        except Exception as e:
            logger.error(f"Error checking plan confirmation need: {e}")
            # Fallback to keyword detection
            confirmation_keywords = [
                "酒店", "hotel", "住宿", "機票", "flight", "航班", "景點", "attraction",
                "行程", "itinerary", "安排", "schedule", "推薦", "recommend"
            ]
            return any(keyword in message_text.lower() or keyword in response.lower() for keyword in confirmation_keywords)
    
    def _create_confirmation_keyboard(self, chat_id: int):
        """Create confirmation keyboard for plan updates"""
        from telegram import InlineKeyboardButton, InlineKeyboardMarkup
        
        keyboard = [
            [
                InlineKeyboardButton("✅ 確認寫入行程", callback_data=f"confirm_plan_{chat_id}"),
                InlineKeyboardButton("❌ 取消", callback_data=f"cancel_plan_{chat_id}")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)
    
    def _create_destination_conflict_keyboard(self, chat_id: int):
        """Create keyboard for destination conflict confirmation"""
        from telegram import InlineKeyboardButton, InlineKeyboardMarkup
        
        keyboard = [
            [
                InlineKeyboardButton("➕ 加入现有行程", callback_data=f"add_to_existing_{chat_id}"),
                InlineKeyboardButton("🆕 新建行程", callback_data=f"create_new_{chat_id}")
            ],
            [
                InlineKeyboardButton("❌ 取消", callback_data=f"cancel_plan_{chat_id}")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)
    
    async def _handle_plan_confirmation(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle plan confirmation callback"""
        query = update.callback_query
        
        # Answer the callback query immediately to prevent timeout
        try:
            await query.answer()
        except Exception as e:
            logger.error(f"Failed to answer callback query: {e}")
            return
        
        chat_id = update.effective_chat.id
        user_name = update.effective_user.first_name or "User"
        data = query.data
        
        if data.startswith("confirm_plan_"):
            # User confirmed - show processing message first
            try:
                await query.edit_message_text(
                    "⏳ *正在處理您的行程...*\n\n"
                    "請稍候，我正在生成結構化數據並寫入數據庫。",
                    parse_mode="Markdown"
                )
            except Exception as e:
                logger.error(f"Failed to edit message: {e}")
                # Send new message instead if edit fails
                await context.bot.send_message(
                    chat_id=chat_id,
                    text="⏳ *正在處理您的行程...*\n\n請稍候，我正在生成結構化數據並寫入數據庫。",
                    parse_mode="Markdown"
                )
            
            # Process the plan update
            await self._process_plan_update(chat_id, context, user_name, should_create_new=False)
            
        elif data.startswith("add_to_existing_"):
            # User chose to add to existing trip
            try:
                await query.edit_message_text(
                    "⏳ *正在更新您的活跃行程...*\n\n"
                    "請稍候，我正在將新內容添加到現有行程中。",
                    parse_mode="Markdown"
                )
            except Exception as e:
                logger.error(f"Failed to edit message: {e}")
                await context.bot.send_message(
                    chat_id=chat_id,
                    text="⏳ *正在更新您的活跃行程...*\n\n請稍候，我正在將新內容添加到現有行程中。",
                    parse_mode="Markdown"
                )
            
            # Process the plan update (add to existing)
            await self._process_plan_update(chat_id, context, user_name, should_create_new=False)
            
        elif data.startswith("create_new_"):
            # User chose to create new trip
            try:
                await query.edit_message_text(
                    "⏳ *正在創建新的行程...*\n\n"
                    "請稍候，我正在創建新行程並歸檔舊行程。",
                    parse_mode="Markdown"
                )
            except Exception as e:
                logger.error(f"Failed to edit message: {e}")
                await context.bot.send_message(
                    chat_id=chat_id,
                    text="⏳ *正在創建新的行程...*\n\n請稍候，我正在創建新行程並歸檔舊行程。",
                    parse_mode="Markdown"
                )
            
            # Process the plan update (create new)
            await self._process_plan_update(chat_id, context, user_name, should_create_new=True)
                
        elif data.startswith("cancel_plan_"):
            await query.edit_message_text("❌ 已取消寫入行程。")
    
    async def _process_plan_update(self, chat_id: int, context: ContextTypes.DEFAULT_TYPE, user_name: str, should_create_new: bool):
        """Process plan update using active trip manager"""
        try:
            # Get recent conversation for context
            recent_messages = conversation_memory.get_recent_context(chat_id, max_messages=10)
            
            # Get the latest LLM natural language response
            latest_llm_response = self._get_latest_llm_response(chat_id)
            
            if not latest_llm_response:
                await context.bot.send_message(
                    chat_id=chat_id,
                    text="❌ 未找到LLM回复，無法生成行程數據。"
                )
                return
            
            # Convert natural language to structured JSON
            structured_plan = await self._format_to_json(latest_llm_response, chat_id)
            
            if structured_plan:
                # Convert to TravelPlan object
                from app.models.travel_plan import TravelPlan, DayItinerary, Activity, ActivityType, Transportation
                from datetime import datetime, timezone
                
                # Convert JSON data to TravelPlan object
                itinerary = []
                for day_data in structured_plan.get("itinerary", []):
                    activities = []
                    for activity_data in day_data.get("activities", []):
                        # Map activity type
                        activity_type = ActivityType.SIGHTSEEING
                        type_mapping = {
                            "sightseeing": ActivityType.SIGHTSEEING,
                            "food": ActivityType.FOOD,
                            "shopping": ActivityType.SHOPPING,
                            "cultural": ActivityType.CULTURAL,
                            "relaxation": ActivityType.RELAXATION
                        }
                        activity_type = type_mapping.get(activity_data.get("type", "sightseeing"), ActivityType.SIGHTSEEING)
                        
                        activity = Activity(
                            name=activity_data.get("name", ""),
                            type=activity_type,
                            location=activity_data.get("location", "待定"),
                            duration=activity_data.get("duration", "待定"),
                            cost=activity_data.get("cost", "待定"),
                            description=activity_data.get("description", ""),
                            tips=activity_data.get("tips", ""),
                            booking_required=activity_data.get("booking_required", False)
                        )
                        activities.append(activity)
                    
                    # Convert meals to string list
                    meals = []
                    for meal in day_data.get("meals", []):
                        if isinstance(meal, dict):
                            meals.append(meal.get("name", "未命名餐食"))
                        else:
                            meals.append(str(meal))
                    
                    # Convert transportation to Transportation objects
                    transportation_objects = []
                    for transport in day_data.get("transportation", []):
                        if isinstance(transport, dict):
                            transport_obj = Transportation(
                                method=transport.get("type", "未知"),
                                from_location=transport.get("from_location", "待定"),
                                to_location=transport.get("to_location", "待定"),
                                cost=transport.get("cost", "待定"),
                                duration=transport.get("duration", "待定"),
                                notes=transport.get("details", transport.get("notes", ""))
                            )
                            transportation_objects.append(transport_obj)
                    
                    day_itinerary = DayItinerary(
                        day=day_data.get("day", 1),
                        theme=day_data.get("theme", f"第{day_data.get('day', 1)}天行程"),
                        activities=activities,
                        meals=meals,
                        transportation=transportation_objects,
                        estimated_cost=day_data.get("estimated_cost", "待定"),
                        tips=day_data.get("tips", "")
                    )
                    itinerary.append(day_itinerary)
                
                # Create TravelPlan object
                import time
                travel_plan = TravelPlan(
                    id=structured_plan.get("id", f"trip_{chat_id}_{int(time.time())}"),
                    chat_id=chat_id,
                    title=structured_plan.get("title", "新行程"),
                    destination=structured_plan.get("destination", "待定"),
                    duration=structured_plan.get("duration", "待定"),
                    travel_type=structured_plan.get("travel_type", "couple"),
                    budget_level=structured_plan.get("budget_level", "moderate"),
                    overview=structured_plan.get("overview", ""),
                    itinerary=itinerary,
                    total_budget_estimate=structured_plan.get("total_budget_estimate", "待定"),
                    created_by=structured_plan.get("created_by", "user"),
                    created_at=datetime.fromisoformat(structured_plan.get("created_at", datetime.now(timezone.utc).isoformat())),
                    updated_at=datetime.fromisoformat(structured_plan.get("updated_at", datetime.now(timezone.utc).isoformat()))
                )
                
                # Use active trip manager to save/update
                if should_create_new:
                    plan_id = active_trip_manager.create_new_active_trip(chat_id, travel_plan)
                    action_text = "创建新行程"
                else:
                    plan_id = active_trip_manager.update_active_trip(chat_id, travel_plan)
                    action_text = "更新活跃行程"
                
                if plan_id:
                    # Send success message
                    trip_link = f"http://localhost:8000/trip/{plan_id}"
                    await context.bot.send_message(
                        chat_id=chat_id,
                        text=f"✅ *{action_text}成功！*\n\n"
                        f"🌐 **查看您的行程：**\n`{trip_link}`\n\n"
                        f"📋 **行程詳情：**\n"
                        f"• 標題：{travel_plan.title}\n"
                        f"• 目的地：{travel_plan.destination}\n"
                        f"• 天數：{travel_plan.duration}\n\n"
                        f"您可以隨時查看和修改您的行程安排。",
                        parse_mode="Markdown"
                    )
                else:
                    await context.bot.send_message(
                        chat_id=chat_id,
                        text=f"❌ {action_text}失敗，請重試。"
                    )
            else:
                await context.bot.send_message(
                    chat_id=chat_id,
                    text="❌ 生成行程數據時出現錯誤，請重試。"
                )
                
        except Exception as e:
            logger.error(f"Error processing plan update: {e}")
            await context.bot.send_message(
                chat_id=chat_id,
                text="❌ 處理行程時出現錯誤，請重試。"
            )
    
    async def _format_to_json(self, natural_language_response: str, chat_id: int) -> dict:
        """Convert natural language response to structured JSON format"""
        try:
            # Generate unique ID
            import time
            unique_id = f"trip_{chat_id}_{int(time.time())}"
            
            format_prompt = f"""
請將以下自然語言行程描述轉換為結構化的JSON格式。

重要提示：
1. 請仔細提取所有具體的景點名稱、餐廳名稱、購物地點等POI信息
2. 對於每個活動，請提供具體的名稱和位置信息
3. 如果是更新現有行程，請保持原有的詳細信息並添加新的內容

自然語言描述：
{natural_language_response}

請按照以下JSON格式輸出：
{{
  "id": "{unique_id}",
  "title": "行程標題",
  "destination": "目的地",
  "duration": "行程天數",
  "travel_type": "solo/couple/family/group/business",
  "budget_level": "moderate/luxury/unlimited",
  "overview": "行程概述",
  "itinerary": [
    {{
      "day": 1,
      "theme": "第一天主題",
      "activities": [
        {{
          "name": "具體景點/活動名稱（如：東京迪士尼樂園、澀谷109購物中心）",
          "type": "sightseeing/food/shopping/cultural/relaxation/transportation",
          "location": "具體地址或區域（如：東京迪士尼樂園、澀谷區）",
          "duration": "時間段（如：上午、下午、9:00-17:00）",
          "cost": "具體費用（如：600元/人、免費）",
          "description": "詳細描述和活動內容",
          "tips": "實用小貼士",
          "booking_required": true/false
        }}
      ],
      "meals": [],
      "transportation": [],
      "estimated_cost": "預估費用",
      "tips": "當天小貼士"
    }}
  ],
  "total_budget_estimate": "總預算預估",
  "created_at": "2024-01-01T00:00:00Z",
  "updated_at": "2024-01-01T00:00:00Z"
}}

請確保：
- 每個活動都有具體的名稱（不要使用"東京遊玩活動"這樣的通用描述）
- 位置信息要具體（如"東京迪士尼樂園"而不是"東京、箱根、河口湖"）
- 提取所有提到的景點、餐廳、購物地點等POI

請只返回JSON格式，不要包含其他文字。
"""
            
            response = await self.llm_service.generate_travel_response(format_prompt, {"chat_id": chat_id})
            
            # Debug: Print the raw LLM response
            logger.info(f"Raw LLM response for JSON formatting: {response}")
            print(f"DEBUG - Raw LLM response: {response}")
            
            # Parse JSON response using JSONParser
            from app.utils.json_parser import JSONParser
            structured_data = JSONParser.parse(response)
            
            logger.info(f"Parsed structured data: {structured_data}")
            print(f"DEBUG - Parsed data: {structured_data}")
            
            # Add timestamps
            from datetime import datetime, timezone
            current_time = datetime.now(timezone.utc).isoformat()
            structured_data["created_at"] = current_time
            structured_data["updated_at"] = current_time
            
            return structured_data
            
        except Exception as e:
            logger.error(f"Error formatting to JSON: {e}")
            return None

    def _get_latest_llm_response(self, chat_id: int) -> str:
        """Get the latest LLM response from conversation memory"""
        try:
            # Get recent messages from conversation memory (returns ConversationMessage objects)
            recent_messages = conversation_memory.get_conversation_history(chat_id, max_messages=20)
            
            # Find the latest message from the assistant (LLM response)
            for message in reversed(recent_messages):
                if message.role == 'assistant':
                    return message.content
            
            return ""
        except Exception as e:
            logger.error(f"Error getting latest LLM response: {e}")
            return ""

    
    async def _save_plan_to_database(self, plan_data: dict, chat_id: int) -> bool:
        """Save structured plan data to database and return success status"""
        try:
            from app.models.travel_plan import TravelPlan, DayItinerary, Activity, ActivityType, Transportation
            from datetime import datetime, timezone
            
            # Check for duplicate plans (same destination within 30 days)
            destination = plan_data.get("destination", "").lower()
            if destination:
                existing_plans = file_storage.get_chat_plans(chat_id)
                for plan_summary in existing_plans:
                    # Normalize destination for comparison (handle different separators)
                    existing_dest = plan_summary.destination.lower()
                    # Replace different separators with a common one for comparison
                    normalized_dest = destination.replace('、', ',').replace('，', ',').replace(' ', '')
                    normalized_existing = existing_dest.replace('、', ',').replace('，', ',').replace(' ', '')
                    
                    if normalized_existing == normalized_dest:
                        # Check if plan was created within last 30 days
                        try:
                            plan_created = plan_summary.created_at
                            if plan_created.tzinfo is None:
                                plan_created = plan_created.replace(tzinfo=timezone.utc)
                            days_diff = (datetime.now(timezone.utc) - plan_created).days
                            if days_diff <= 30:
                                # Instead of skipping, update the existing plan
                                logger.info(f"Duplicate plan found for destination {destination}, updating existing plan")
                                return await self._update_existing_plan(plan_data, plan_summary.id, chat_id)
                        except Exception as e:
                            logger.error(f"Error checking plan date: {e}")
                            continue
            
            # Convert JSON data to TravelPlan object
            itinerary = []
            for day_data in plan_data.get("itinerary", []):
                activities = []
                for activity_data in day_data.get("activities", []):
                    # Map activity type
                    activity_type = ActivityType.SIGHTSEEING
                    type_mapping = {
                        "sightseeing": ActivityType.SIGHTSEEING,
                        "food": ActivityType.FOOD,
                        "shopping": ActivityType.SHOPPING,
                        "cultural": ActivityType.CULTURAL,
                        "relaxation": ActivityType.RELAXATION
                    }
                    activity_type = type_mapping.get(activity_data.get("type", "sightseeing"), ActivityType.SIGHTSEEING)
                    
                    activity = Activity(
                        name=activity_data.get("name", ""),
                        type=activity_type,
                        location=activity_data.get("location", "待定"),
                        duration=activity_data.get("duration", "待定"),
                        cost=activity_data.get("cost", "待定"),
                        description=activity_data.get("description", ""),
                        tips=activity_data.get("tips", ""),
                        booking_required=activity_data.get("booking_required", False)
                    )
                    activities.append(activity)
                
                # Convert meals to string list
                meals = []
                for meal in day_data.get("meals", []):
                    if isinstance(meal, dict):
                        meals.append(meal.get("name", "未命名餐食"))
                    else:
                        meals.append(str(meal))
                
                # Convert transportation to Transportation objects
                transportation_objects = []
                for transport in day_data.get("transportation", []):
                    if isinstance(transport, dict):
                        transport_obj = Transportation(
                            method=transport.get("type", "未知"),
                            from_location=transport.get("from_location", "待定"),
                            to_location=transport.get("to_location", "待定"),
                            cost=transport.get("cost", "待定"),
                            duration=transport.get("duration", "待定"),
                            notes=transport.get("details", transport.get("notes", ""))
                        )
                        transportation_objects.append(transport_obj)
                
                day_itinerary = DayItinerary(
                    day=day_data.get("day", 1),
                    theme=day_data.get("theme", f"第{day_data.get('day', 1)}天行程"),
                    activities=activities,
                    meals=meals,
                    transportation=transportation_objects,
                    estimated_cost=day_data.get("estimated_cost", "待定"),
                    tips=day_data.get("tips", "")
                )
                itinerary.append(day_itinerary)
            
            # Create TravelPlan object
            import time
            travel_plan = TravelPlan(
                id=plan_data.get("id", f"trip_{chat_id}_{int(time.time())}"),
                chat_id=chat_id,
                title=plan_data.get("title", "新行程"),
                destination=plan_data.get("destination", "待定"),
                duration=plan_data.get("duration", "待定"),
                travel_type=plan_data.get("travel_type", "couple"),
                budget_level=plan_data.get("budget_level", "moderate"),
                overview=plan_data.get("overview", ""),
                itinerary=itinerary,
                total_budget_estimate=plan_data.get("total_budget_estimate", "待定"),
                created_by=plan_data.get("created_by", "user"),
                created_at=datetime.fromisoformat(plan_data.get("created_at", datetime.now(timezone.utc).isoformat())),
                updated_at=datetime.fromisoformat(plan_data.get("updated_at", datetime.now(timezone.utc).isoformat()))
            )
            
            # Save to storage
            plan_storage.save_plan(travel_plan)
            file_storage.save_plan(travel_plan)
            
            logger.info(f"Successfully saved structured plan {travel_plan.id} to database")
            return True
            
        except Exception as e:
            logger.error(f"Error saving plan to database: {e}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return False
    
    async def _update_existing_plan(self, plan_data: dict, existing_plan_id: str, chat_id: int) -> bool:
        """Update an existing plan with new data"""
        try:
            from app.models.travel_plan import TravelPlan, DayItinerary, Activity, ActivityType, Transportation
            from datetime import datetime, timezone
            
            # Get the existing plan
            existing_plan = file_storage.get_plan(existing_plan_id)
            if not existing_plan:
                logger.error(f"Existing plan {existing_plan_id} not found")
                return False
            
            # Convert new JSON data to TravelPlan object (same logic as _save_plan_to_database)
            itinerary = []
            for day_data in plan_data.get("itinerary", []):
                activities = []
                for activity_data in day_data.get("activities", []):
                    # Map activity type
                    activity_type = ActivityType.SIGHTSEEING
                    type_mapping = {
                        "sightseeing": ActivityType.SIGHTSEEING,
                        "food": ActivityType.FOOD,
                        "shopping": ActivityType.SHOPPING,
                        "cultural": ActivityType.CULTURAL,
                        "relaxation": ActivityType.RELAXATION,
                        "transportation": ActivityType.SIGHTSEEING  # Map transportation to sightseeing
                    }
                    activity_type = type_mapping.get(activity_data.get("type", "sightseeing"), ActivityType.SIGHTSEEING)
                    
                    activity = Activity(
                        name=activity_data.get("name", ""),
                        type=activity_type,
                        location=activity_data.get("location", "待定"),
                        duration=activity_data.get("duration", "待定"),
                        cost=activity_data.get("cost", "待定"),
                        description=activity_data.get("description", ""),
                        tips=activity_data.get("tips", ""),
                        booking_required=activity_data.get("booking_required", False)
                    )
                    activities.append(activity)
                
                # Convert meals to string list
                meals = []
                for meal in day_data.get("meals", []):
                    if isinstance(meal, dict):
                        meals.append(meal.get("name", "未命名餐食"))
                    else:
                        meals.append(str(meal))
                
                # Convert transportation to Transportation objects
                transportation_objects = []
                for transport in day_data.get("transportation", []):
                    if isinstance(transport, dict):
                        transport_obj = Transportation(
                            method=transport.get("type", "未知"),
                            from_location=transport.get("from_location", "待定"),
                            to_location=transport.get("to_location", "待定"),
                            cost=transport.get("cost", "待定"),
                            duration=transport.get("duration", "待定"),
                            notes=transport.get("details", transport.get("notes", ""))
                        )
                        transportation_objects.append(transport_obj)
                
                day_itinerary = DayItinerary(
                    day=day_data.get("day", 1),
                    theme=day_data.get("theme", f"第{day_data.get('day', 1)}天行程"),
                    activities=activities,
                    meals=meals,
                    transportation=transportation_objects,
                    estimated_cost=day_data.get("estimated_cost", "待定"),
                    tips=day_data.get("tips", "")
                )
                itinerary.append(day_itinerary)
            
            # Create updated TravelPlan object
            updated_plan = TravelPlan(
                id=existing_plan_id,  # Keep the same ID
                title=plan_data.get("title", existing_plan.title),
                destination=plan_data.get("destination", existing_plan.destination),
                duration=plan_data.get("duration", existing_plan.duration),
                travel_dates=plan_data.get("travel_dates", existing_plan.travel_dates),
                travel_type=existing_plan.travel_type,  # Keep existing type
                budget_level=existing_plan.budget_level,  # Keep existing budget level
                group_size=existing_plan.group_size,  # Keep existing group size
                overview=plan_data.get("overview", existing_plan.overview),
                accommodations=existing_plan.accommodations,  # Keep existing accommodations
                itinerary=itinerary,  # Use new itinerary
                total_budget_estimate=plan_data.get("total_budget_estimate", existing_plan.total_budget_estimate),
                packing_list=existing_plan.packing_list,  # Keep existing packing list
                local_tips=existing_plan.local_tips,  # Keep existing local tips
                emergency_info=existing_plan.emergency_info,  # Keep existing emergency info
                created_at=existing_plan.created_at,  # Keep original creation date
                created_by=existing_plan.created_by,  # Keep original creator
                chat_id=existing_plan.chat_id,  # Keep original chat_id
                version=existing_plan.version + 1,  # Increment version
                tags=existing_plan.tags  # Keep existing tags
            )
            
            # Update the plan in storage
            file_storage.plans[existing_plan_id] = updated_plan
            
            logger.info(f"Successfully updated plan {existing_plan_id} for chat {chat_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error updating existing plan: {e}")
            return False
    
    async def _parse_llm_response_with_llm(self, llm_response: str) -> list:
        """Use LLM to parse natural language response into structured itinerary data"""
        try:
            from app.models.travel_plan import DayItinerary, Activity, ActivityType
            
            # Create a prompt asking LLM to parse the natural language response
            parse_prompt = f"""
請將以下自然語言行程描述解析為結構化的JSON格式。

行程描述：
{llm_response}

請按照以下JSON格式輸出，每個活動包含：
- name: 活動名稱
- type: 活動類型 (sightseeing/food/shopping/cultural/relaxation)
- location: 地點
- duration: 時間段 (上午/中午/下午/晚上)
- cost: 費用 (如果知道)
- description: 詳細描述
- tips: 小貼士
- booking_required: 是否需要預訂

格式示例：
{{
  "days": [
    {{
      "day": 1,
      "theme": "第一天主題",
      "activities": [
        {{
          "name": "活動名稱",
          "type": "sightseeing",
          "location": "地點",
          "duration": "上午",
          "cost": "待定",
          "description": "詳細描述",
          "tips": "小貼士",
          "booking_required": false
        }}
      ]
    }}
  ]
}}

請只返回JSON格式，不要包含其他文字。
"""
            
            # Get structured response from LLM
            structured_response = await self.llm_service.generate_response(parse_prompt, use_follow_up=False)
            
            # Parse JSON response
            import json
            try:
                structured_data = json.loads(structured_response.strip())
                
                # Convert to DayItinerary objects
                itinerary = []
                for day_data in structured_data.get("days", []):
                    activities = []
                    for activity_data in day_data.get("activities", []):
                        # Map activity type
                        activity_type = ActivityType.SIGHTSEEING
                        type_mapping = {
                            "sightseeing": ActivityType.SIGHTSEEING,
                            "food": ActivityType.FOOD,
                            "shopping": ActivityType.SHOPPING,
                            "cultural": ActivityType.CULTURAL,
                            "relaxation": ActivityType.RELAXATION
                        }
                        activity_type = type_mapping.get(activity_data.get("type", "sightseeing"), ActivityType.SIGHTSEEING)
                        
                        activity = Activity(
                            name=activity_data.get("name", ""),
                            type=activity_type,
                            location=activity_data.get("location", "待定"),
                            duration=activity_data.get("duration", "待定"),
                            cost=activity_data.get("cost", "待定"),
                            description=activity_data.get("description", ""),
                            tips=activity_data.get("tips", ""),
                            booking_required=activity_data.get("booking_required", False)
                        )
                        activities.append(activity)
                    
                    day_itinerary = DayItinerary(
                        day=day_data.get("day", 1),
                        theme=day_data.get("theme", f"第{day_data.get('day', 1)}天行程"),
                        activities=activities,
                        meals=[],
                        transportation=[],
                        estimated_cost="待定",
                        tips=""
                    )
                    itinerary.append(day_itinerary)
                
                return itinerary
                
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse LLM JSON response: {e}")
                logger.error(f"LLM response: {structured_response}")
                return []
                
        except Exception as e:
            logger.error(f"Error parsing LLM response with LLM: {e}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return []

    async def _parse_and_store_flight_info(self, query, value: str, user_choice: str, chat_id: int, user_name: str):
        """Parse flight information from user choice and store it in trip data"""
        try:
            logger.info(f"Parsing flight info for choice: {value}, user_choice: {user_choice}")
            
            # Get the original message text that contains flight options
            original_text = query.message.text
            logger.info(f"Original message text: {original_text}")
            
            # Parse flight information from the original message
            flight_info = self._extract_flight_info_from_text(original_text, value)
            
            if flight_info:
                # Get current active trip
                active_plan_id = file_storage.get_active_plan(chat_id)
                if active_plan_id:
                    # Load current trip data
                    trip_data = file_storage.get_plan(active_plan_id)
                    if trip_data:
                        # Update trip data with flight information
                        updated_trip = self._update_trip_with_flight_info(trip_data, flight_info)
                        
                        # Save updated trip
                        file_storage.save_plan(active_plan_id, updated_trip)
                        logger.info(f"Updated trip {active_plan_id} with flight info: {flight_info}")
                        
                        # Send confirmation message
                        await query.message.reply_text(
                            f"✅ 已成功将{value}的航班信息添加到您的行程中！\n\n"
                            f"📋 航班详情：\n"
                            f"• 去程：{flight_info.get('outbound', {}).get('flight_number', 'N/A')}\n"
                            f"• 回程：{flight_info.get('return', {}).get('flight_number', 'N/A')}\n\n"
                            f"🌐 查看完整行程：http://localhost:8000/trip/{active_plan_id}"
                        )
                    else:
                        logger.error(f"Could not load trip data for {active_plan_id}")
                else:
                    logger.error(f"No active plan found for chat_id {chat_id}")
            else:
                logger.warning(f"Could not extract flight info from text for choice: {value}")
                
        except Exception as e:
            logger.error(f"Error parsing and storing flight info: {e}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")

    def _extract_flight_info_from_text(self, text: str, selected_choice: str) -> dict:
        """Extract flight information from the original message text based on selected choice"""
        try:
            import re
            
            # Look for the selected choice pattern - support both formats
            # Format 1: "方案A｜中国东方航空：直飞，方便快捷"
            choice_pattern1 = rf"{selected_choice}｜(.*?)(?=\n\n方案|$)"
            # Format 2: "方案A | 全日空 (ANA) 舒适的航空公司"
            choice_pattern2 = rf"{selected_choice}\s*\|\s*(.*?)(?=\n\n方案|$)"
            
            choice_match = re.search(choice_pattern1, text, re.DOTALL) or re.search(choice_pattern2, text, re.DOTALL)
            
            if not choice_match:
                logger.warning(f"Could not find choice pattern for {selected_choice}")
                return {}
            
            # Extract the content after the choice
            choice_content = choice_match.group(1)
            logger.info(f"Choice content: {choice_content}")
            
            # Parse flight segments
            flight_info = {
                'outbound': {},
                'return': {}
            }
            
            # Look for outbound flight pattern - support both formats
            # Format 1: 去程：MU 501 (上海浦东国际机场（PVG） 09:00 → 大阪关西国际机场（KIX） 12:40)
            outbound_pattern1 = r'去程[：:]\s*([A-Z]{2}\s*\d{3,4})\s*\(([^（]+)（([A-Z]{3})）\s*(\d{1,2}:\d{2})\s*→\s*([^（]+)（([A-Z]{3})）\s*(\d{1,2}:\d{2})\)'
            # Format 2: - 去程10月1日: NH 968 上海浦东国际机场 (PVG) 10:20 → 东京羽田机场 (HND) 14:00
            outbound_pattern2 = r'去程\d+月\d+日[：:]\s*([A-Z]{2}\s*\d{3,4})\s*([^(]+)\s*\(([A-Z]{3})\)\s*(\d{1,2}:\d{2})\s*→\s*([^(]+)\s*\(([A-Z]{3})\)\s*(\d{1,2}:\d{2})'
            
            outbound_match = re.search(outbound_pattern1, choice_content) or re.search(outbound_pattern2, choice_content)
            
            if outbound_match:
                if re.search(outbound_pattern1, choice_content):
                    # Format 1
                    flight_info['outbound'] = {
                        'flight_number': outbound_match.group(1),
                        'departure_airport': outbound_match.group(2).strip(),
                        'departure_code': outbound_match.group(3),
                        'departure_time': outbound_match.group(4),
                        'arrival_airport': outbound_match.group(5).strip(),
                        'arrival_code': outbound_match.group(6),
                        'arrival_time': outbound_match.group(7)
                    }
                else:
                    # Format 2
                    flight_info['outbound'] = {
                        'flight_number': outbound_match.group(1),
                        'departure_airport': outbound_match.group(2).strip(),
                        'departure_code': outbound_match.group(3),
                        'departure_time': outbound_match.group(4),
                        'arrival_airport': outbound_match.group(5).strip(),
                        'arrival_code': outbound_match.group(6),
                        'arrival_time': outbound_match.group(7)
                    }
            
            # Look for return flight pattern - support both formats
            # Format 1: 回程：MU 502 (大阪关西国际机场（KIX） 19:15 → 上海浦东国际机场（PVG） 22:00)
            return_pattern1 = r'回程[：:]\s*([A-Z]{2}\s*\d{3,4})\s*\(([^（]+)（([A-Z]{3})）\s*(\d{1,2}:\d{2})\s*→\s*([^（]+)（([A-Z]{3})）\s*(\d{1,2}:\d{2})\)'
            # Format 2: - 回程10月5日: NH 969 东京羽田机场 (HND) 17:00 → 上海浦东国际机场 (PVG) 20:15
            return_pattern2 = r'回程\d+月\d+日[：:]\s*([A-Z]{2}\s*\d{3,4})\s*([^(]+)\s*\(([A-Z]{3})\)\s*(\d{1,2}:\d{2})\s*→\s*([^(]+)\s*\(([A-Z]{3})\)\s*(\d{1,2}:\d{2})'
            
            return_match = re.search(return_pattern1, choice_content) or re.search(return_pattern2, choice_content)
            
            if return_match:
                if re.search(return_pattern1, choice_content):
                    # Format 1
                    flight_info['return'] = {
                        'flight_number': return_match.group(1),
                        'departure_airport': return_match.group(2).strip(),
                        'departure_code': return_match.group(3),
                        'departure_time': return_match.group(4),
                        'arrival_airport': return_match.group(5).strip(),
                        'arrival_code': return_match.group(6),
                        'arrival_time': return_match.group(7)
                    }
                else:
                    # Format 2
                    flight_info['return'] = {
                        'flight_number': return_match.group(1),
                        'departure_airport': return_match.group(2).strip(),
                        'departure_code': return_match.group(3),
                        'departure_time': return_match.group(4),
                        'arrival_airport': return_match.group(5).strip(),
                        'arrival_code': return_match.group(6),
                        'arrival_time': return_match.group(7)
                    }
            
            logger.info(f"Extracted flight info: {flight_info}")
            return flight_info
            
        except Exception as e:
            logger.error(f"Error extracting flight info: {e}")
            return {}

    def _update_trip_with_flight_info(self, trip_data: dict, flight_info: dict) -> dict:
        """Update trip data with flight information"""
        try:
            # Update departure_info with flight details
            if 'departure_info' not in trip_data:
                trip_data['departure_info'] = {}
            
            # Add flight information to departure_info
            trip_data['departure_info']['flight_info'] = flight_info
            
            # Update category_views with transportation information
            if 'category_views' not in trip_data:
                trip_data['category_views'] = {}
            if 'transportation' not in trip_data['category_views']:
                trip_data['category_views']['transportation'] = {}
            
            # Add flight details to transportation category
            trip_data['category_views']['transportation'] = {
                'flights': flight_info,
                'summary': f"已确认航班：{flight_info.get('outbound', {}).get('flight_number', 'N/A')} 和 {flight_info.get('return', {}).get('flight_number', 'N/A')}"
            }
            
            # Add flight items to the first day if it exists
            if 'days' in trip_data and trip_data['days']:
                first_day = trip_data['days'][0]
                if 'items' not in first_day:
                    first_day['items'] = []
                
                # Add outbound flight as first item
                if flight_info.get('outbound'):
                    outbound_item = {
                        'item_id': f"flight_outbound_{int(time.time())}",
                        'type': 'transport',
                        'title': f"航班 {flight_info['outbound']['flight_number']}",
                        'time': {
                            'start': flight_info['outbound']['departure_time'],
                            'end': flight_info['outbound']['arrival_time'],
                            'timezone': 'JST'
                        },
                        'location': {
                            'name': f"{flight_info['outbound']['departure_airport']} → {flight_info['outbound']['arrival_airport']}",
                            'address': f"{flight_info['outbound']['departure_code']} → {flight_info['outbound']['arrival_code']}",
                            'coordinates': None
                        },
                        'transport_info': f"国际航班 {flight_info['outbound']['flight_number']}",
                        'booking': {
                            'required': True,
                            'methods': ['官网', '携程', '飞猪'],
                            'links': {}
                        },
                        'notes': f"去程航班：{flight_info['outbound']['flight_number']}",
                        'order_index': 0
                    }
                    first_day['items'].insert(0, outbound_item)
                
                # Add return flight to the last day
                if flight_info.get('return') and len(trip_data['days']) > 1:
                    last_day = trip_data['days'][-1]
                    if 'items' not in last_day:
                        last_day['items'] = []
                    
                    return_item = {
                        'item_id': f"flight_return_{int(time.time())}",
                        'type': 'transport',
                        'title': f"航班 {flight_info['return']['flight_number']}",
                        'time': {
                            'start': flight_info['return']['departure_time'],
                            'end': flight_info['return']['arrival_time'],
                            'timezone': 'JST'
                        },
                        'location': {
                            'name': f"{flight_info['return']['departure_airport']} → {flight_info['return']['arrival_airport']}",
                            'address': f"{flight_info['return']['departure_code']} → {flight_info['return']['arrival_code']}",
                            'coordinates': None
                        },
                        'transport_info': f"国际航班 {flight_info['return']['flight_number']}",
                        'booking': {
                            'required': True,
                            'methods': ['官网', '携程', '飞猪'],
                            'links': {}
                        },
                        'notes': f"回程航班：{flight_info['return']['flight_number']}",
                        'order_index': len(last_day['items'])
                    }
                    last_day['items'].append(return_item)
            
            logger.info(f"Updated trip data with flight info")
            return trip_data
            
        except Exception as e:
            logger.error(f"Error updating trip with flight info: {e}")
            return trip_data