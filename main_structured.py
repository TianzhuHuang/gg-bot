"""
使用结构化LLM服务的主程序
避免JSON解析问题，直接使用OpenAI Function Calling
"""
import logging
from dotenv import load_dotenv
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters
from app.config.settings import settings
from app.handlers.structured_message_handlers import structured_message_handlers

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)


class StructuredTravelBot:
    def __init__(self):
        self.application = Application.builder().token(settings.telegram_bot_token).build()
        self.handlers = structured_message_handlers
        self._setup_handlers()

    def _setup_handlers(self):
        """Setup message handlers for the bot"""
        # Basic command handlers
        self.application.add_handler(CommandHandler("start", self.handlers.start_command))
        self.application.add_handler(CommandHandler("help", self.handlers.help_command))
        self.application.add_handler(CommandHandler("plans", self.handlers.plans_command))
        
        # Message handlers
        self.application.add_handler(
            MessageHandler(filters.TEXT & ~filters.COMMAND, self.handlers.handle_text)
        )
        
        # Callback query handler
        self.application.add_handler(CallbackQueryHandler(self.handlers.handle_callback))

    def run(self):
        """Start the bot"""
        # Add error handler
        self.application.add_error_handler(self.handlers.error_handler)
        
        logger.info(f"Starting {settings.bot_name} (Structured Version)...")
        logger.info(f"Using OpenAI model: {settings.openai_model}")
        logger.info("Using OpenAI Function Calling for structured output")
        
        # Run the application
        self.application.run_polling()


def main():
    try:
        # Validate settings (will raise validation error if missing required fields)
        logger.info(f"Initializing {settings.bot_name} (Structured Version)...")
        logger.info(f"Bot description: {settings.bot_description}")
        
        # Create and run the bot
        bot = StructuredTravelBot()
        bot.run()
        
    except Exception as e:
        logger.error(f"Failed to start bot: {e}")
        logger.error("Please check your .env file has all required variables:")
        logger.error("TELEGRAM_BOT_TOKEN=your_telegram_bot_token")
        logger.error("OPENAI_API_KEY=your_openai_api_key")


if __name__ == "__main__":
    main()
