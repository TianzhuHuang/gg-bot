#!/usr/bin/env python3
"""
Demo script for Phase 3 - Dynamic Trip Updates
This script demonstrates the new dynamic trip update functionality
"""
import asyncio
import logging
from app.services.database import database_service
from app.services.trip_update_service import trip_update_service
from app.utils.complete_sample_data import create_complete_sample_trip

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def demo_phase3_features():
    """Demonstrate Phase 3 features"""
    
    print("🎯 Phase 3 Demo - Dynamic Trip Updates & Web Integration")
    print("=" * 70)
    
    try:
        # Initialize database
        await database_service.initialize()
        print("✅ Database initialized")
        
        # Create a sample trip
        sample_trip = create_complete_sample_trip()
        sample_trip.trip_id = "demo_trip_001"
        sample_trip.user_id = "user_demo"
        sample_trip.chat_id = 999999
        
        # Save trip to database
        trip_id = await database_service.save_trip(sample_trip)
        print(f"✅ Demo trip created: {trip_id}")
        
        # Get the trip
        trip = await database_service.get_trip(trip_id)
        web_url = trip_update_service.get_trip_web_url(trip_id)
        
        print(f"\n📋 Trip Details:")
        print(f"   - Name: {trip.trip_name}")
        print(f"   - Days: {len(trip.days)}")
        print(f"   - Web URL: {web_url}")
        
        # Demo scenarios
        print(f"\n🎬 Demo Scenarios:")
        print("=" * 50)
        
        # Scenario 1: Simple update (no conflicts)
        print(f"\n1️⃣ Scenario 1: Simple Update (No Conflicts)")
        print("-" * 40)
        
        user_message_1 = "我想在第二天添加東京塔這個景點"
        has_conflicts_1, message_1, data_1 = await trip_update_service.generate_trip_update(
            chat_id=999999,
            user_message=user_message_1,
            current_trip=trip
        )
        
        print(f"   User: {user_message_1}")
        print(f"   Bot: {message_1}")
        print(f"   Has conflicts: {has_conflicts_1}")
        
        if not has_conflicts_1:
            # Simulate confirmation
            success, confirm_msg, updated_trip_id = await trip_update_service.confirm_update(
                chat_id=999999,
                confirmation=True,
                user_name="DemoUser"
            )
            print(f"   After confirmation: {confirm_msg}")
        
        # Scenario 2: Conflicting update
        print(f"\n2️⃣ Scenario 2: Conflicting Update")
        print("-" * 40)
        
        user_message_2 = "我想在第二天晚上預訂酒店，但那個時間已經有晚餐安排了"
        has_conflicts_2, message_2, data_2 = await trip_update_service.generate_trip_update(
            chat_id=999999,
            user_message=user_message_2,
            current_trip=trip
        )
        
        print(f"   User: {user_message_2}")
        print(f"   Bot: {message_2}")
        print(f"   Has conflicts: {has_conflicts_2}")
        
        if has_conflicts_2:
            print(f"   ⚠️ User needs to confirm this update")
            print(f"   User can reply: '確認' or '取消'")
        
        # Scenario 3: New trip creation
        print(f"\n3️⃣ Scenario 3: New Trip Creation")
        print("-" * 40)
        
        user_message_3 = "我想規劃一個新的行程：上海到巴黎，7天"
        has_conflicts_3, message_3, data_3 = await trip_update_service.generate_trip_update(
            chat_id=888888,  # Different chat ID
            user_message=user_message_3,
            current_trip=None  # No existing trip
        )
        
        print(f"   User: {user_message_3}")
        print(f"   Bot: {message_3}")
        print(f"   Has conflicts: {has_conflicts_3}")
        
        # Show web integration
        print(f"\n🌐 Web Integration:")
        print("-" * 40)
        print(f"   - Trip web page: {web_url}")
        print(f"   - API endpoint: http://localhost:8000/api/trips/{trip_id}")
        print(f"   - User trips: http://localhost:8000/api/user/user_demo/trips")
        
        # Show bot integration
        print(f"\n🤖 Bot Integration:")
        print("-" * 40)
        print(f"   - Chat ID: 999999")
        print(f"   - User can send messages like:")
        print(f"     • '我想修改第二天的行程'")
        print(f"     • '添加一個新的景點'")
        print(f"     • '更改酒店預訂'")
        print(f"   - Bot will detect conflicts and ask for confirmation")
        print(f"   - After confirmation, web page updates automatically")
        
        print(f"\n✨ Phase 3 Features Summary:")
        print("=" * 50)
        print(f"   ✅ Dynamic trip updates via bot messages")
        print(f"   ✅ Conflict detection and user confirmation")
        print(f"   ✅ Real-time web page updates")
        print(f"   ✅ Database persistence")
        print(f"   ✅ API endpoints for web integration")
        print(f"   ✅ Support for both 1v1 and group chats")
        
        print(f"\n🚀 Ready for Testing!")
        print("=" * 50)
        print(f"   1. Start bot: python3 main.py")
        print(f"   2. Start web: python3 trip_viewer_production.py")
        print(f"   3. Send messages to bot in Telegram")
        print(f"   4. Visit web URL to see updates")
        
    except Exception as e:
        logger.error(f"Demo failed: {e}")
        print(f"❌ Demo failed: {e}")
    
    finally:
        await database_service.close()
        print(f"\n🔒 Database connection closed")


if __name__ == "__main__":
    print("🎭 Phase 3 Demo - Dynamic Trip Updates")
    print("This script demonstrates the new dynamic functionality")
    print()
    
    asyncio.run(demo_phase3_features())
    
    print("\n🎉 Demo completed!")
    print("Ready to test with real Telegram messages!")











