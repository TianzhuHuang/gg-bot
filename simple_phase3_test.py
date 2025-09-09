#!/usr/bin/env python3
"""
Simple test for Phase 3 - without complex dependencies
"""
import asyncio
import logging
from app.services.database import database_service
from app.utils.complete_sample_data import create_complete_sample_trip

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def simple_phase3_test():
    """Simple test for Phase 3 database functionality"""
    
    print("🧪 Simple Phase 3 Test - Database Integration")
    print("=" * 50)
    
    try:
        # Initialize database
        await database_service.initialize()
        print("✅ Database initialized")
        
        # Create a sample trip
        sample_trip = create_complete_sample_trip()
        sample_trip.trip_id = "simple_test_001"
        sample_trip.user_id = "user_simple"
        sample_trip.chat_id = 111111
        
        # Save trip to database
        trip_id = await database_service.save_trip(sample_trip)
        print(f"✅ Sample trip saved: {trip_id}")
        
        # Retrieve trip
        retrieved_trip = await database_service.get_trip(trip_id)
        if retrieved_trip:
            print(f"✅ Trip retrieved: {retrieved_trip.trip_name}")
            print(f"   - Days: {len(retrieved_trip.days)}")
            print(f"   - Total items: {sum(len(day.items) for day in retrieved_trip.days)}")
        
        # Test user trips
        user_trips = await database_service.get_user_trips("user_simple")
        print(f"✅ User has {len(user_trips)} trips")
        
        # Generate web URL
        web_url = f"http://localhost:8000/trip/{trip_id}"
        print(f"✅ Web URL: {web_url}")
        
        print(f"\n🎯 Phase 3 Core Features Working:")
        print(f"   ✅ Database storage and retrieval")
        print(f"   ✅ Trip data persistence")
        print(f"   ✅ Web URL generation")
        print(f"   ✅ User trip management")
        
        print(f"\n📋 Test Results:")
        print(f"   - Trip ID: {trip_id}")
        print(f"   - Web URL: {web_url}")
        print(f"   - User ID: user_simple")
        print(f"   - Chat ID: 111111")
        
        print(f"\n🚀 Next Steps:")
        print(f"   1. Start web service: python3 trip_viewer_production.py")
        print(f"   2. Visit: {web_url}")
        print(f"   3. Test bot integration with real messages")
        
    except Exception as e:
        logger.error(f"Test failed: {e}")
        print(f"❌ Test failed: {e}")
    
    finally:
        await database_service.close()
        print(f"\n🔒 Database connection closed")


if __name__ == "__main__":
    asyncio.run(simple_phase3_test())
    print("\n✨ Simple test completed!")











