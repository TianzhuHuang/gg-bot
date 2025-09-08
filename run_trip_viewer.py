#!/usr/bin/env python3
"""
Startup script for the Trip Viewer web application
"""
import asyncio
import logging
from app.web.trip_viewer import app
from app.services.database import database_service
from app.utils.sample_data import create_sample_trip

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def setup_sample_data():
    """Setup sample data for testing"""
    try:
        # Create sample trip
        sample_trip = create_sample_trip()
        
        # Save to database
        trip_id = await database_service.save_trip(sample_trip)
        logger.info(f"Sample trip saved with ID: {trip_id}")
        
        return trip_id
    except Exception as e:
        logger.error(f"Failed to setup sample data: {e}")
        return None


async def main():
    """Main startup function"""
    try:
        # Initialize database
        await database_service.initialize()
        logger.info("Database initialized successfully")
        
        # Setup sample data
        trip_id = await setup_sample_data()
        if trip_id:
            logger.info(f"Sample trip available at: http://localhost:8000/trip/{trip_id}")
        
        # Start the web server
        import uvicorn
        logger.info("Starting Trip Viewer web server on http://localhost:8000")
        uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
        
    except Exception as e:
        logger.error(f"Failed to start application: {e}")
    finally:
        await database_service.close()


if __name__ == "__main__":
    asyncio.run(main())

