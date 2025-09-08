#!/usr/bin/env python3
"""
Production version of Trip Viewer for waypal.ai deployment
"""
from fastapi import FastAPI, HTTPException, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional, List
import logging
import json
import os
from datetime import datetime
from app.utils.complete_sample_data import create_complete_sample_trip
from app.services.user_preference_service import user_preference_service
from app.services.file_storage import file_storage
from app.services.plan_storage import plan_storage
from app.services.enhanced_converter import enhanced_converter
from app.models.travel_plan import TravelPlan
from app.models.enhanced_travel_plan import EnhancedTravelPlan

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Custom JSON encoder for datetime objects
class DateTimeEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)

# Create FastAPI app
app = FastAPI(
    title="Waypal Trip Viewer",
    version="1.0.0",
    description="AI-powered travel planning assistant"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Templates
templates = Jinja2Templates(directory="templates")

# Add custom JSON encoder to Jinja2 environment
def tojson_filter(obj):
    return json.dumps(obj, cls=DateTimeEncoder, ensure_ascii=False)

templates.env.filters['tojson'] = tojson_filter

# Create sample trip data
sample_trip = create_complete_sample_trip()

# In-memory storage for user preferences (in production, use database)
user_preferences_storage = {}

async def convert_travel_plan_to_enhanced(trip: TravelPlan) -> EnhancedTravelPlan:
    """Convert TravelPlan to EnhancedTravelPlan for template compatibility"""
    return await enhanced_converter.convert_travel_plan_to_enhanced(trip)

@app.get("/", response_class=HTMLResponse)
async def index():
    """Main page - trip list"""
    return templates.TemplateResponse("trip_index.html", {"request": {}})


@app.get("/trip/{trip_id}", response_class=HTMLResponse)
async def view_trip(trip_id: str):
    """View specific trip"""
    if trip_id == "sample":
        trip = sample_trip
        return templates.TemplateResponse("trip_viewer.html", {
            "request": {},
            "trip": trip
        })
    else:
        # For dynamic trips, try plan_storage first, then file_storage
        basic_trip = plan_storage.get_plan(trip_id)
        if not basic_trip:
            # Reload file storage to get latest data
            file_storage.reload_from_file()
            basic_trip = file_storage.get_plan(trip_id)
        
        if not basic_trip:
            raise HTTPException(status_code=404, detail="Trip not found")
        
        # Convert TravelPlan to EnhancedTravelPlan format for template compatibility
        enhanced_trip = await convert_travel_plan_to_enhanced(basic_trip)
        return templates.TemplateResponse("trip_viewer.html", {
            "request": {},
            "trip": enhanced_trip
        })


@app.get("/api/trips/{trip_id}")
async def get_trip_api(trip_id: str):
    """Get trip data as JSON"""
    if trip_id == "sample":
        trip = sample_trip
    else:
        # Try plan_storage first, then file_storage
        basic_trip = plan_storage.get_plan(trip_id)
        if not basic_trip:
            # Reload file storage to get latest data
            file_storage.reload_from_file()
            basic_trip = file_storage.get_plan(trip_id)
        
        if not basic_trip:
            raise HTTPException(status_code=404, detail="Trip not found")
        
        # Convert to enhanced format
        trip = await convert_travel_plan_to_enhanced(basic_trip)
    
    if hasattr(trip, 'model_dump'):
        return trip.model_dump()
    else:
        return trip.dict()


@app.get("/api/trips/{trip_id}/map")
async def get_trip_map(trip_id: str):
    """Get trip map data"""
    if trip_id == "sample":
        trip = sample_trip
        return {
            "overview_map": trip.overview_map.model_dump(),
            "days": [
                {
                    "day_number": day.day_number,
                    "route": day.route,
                    "items": [
                        {
                            "type": item.type,
                            "title": item.title,
                            "location": item.location.model_dump() if item.location else None,
                            "time": item.time.model_dump() if item.time else None
                        }
                        for item in day.items
                    ]
                }
                for day in trip.days
            ]
        }
    else:
        # Try plan_storage first, then file_storage
        basic_trip = plan_storage.get_plan(trip_id)
        if not basic_trip:
            # Reload file storage to get latest data
            file_storage.reload_from_file()
            basic_trip = file_storage.get_plan(trip_id)
        
        if not basic_trip:
            raise HTTPException(status_code=404, detail="Trip not found")
        
        # Convert to enhanced format
        trip = await convert_travel_plan_to_enhanced(basic_trip)
        
        return {
            "overview_map": trip.overview_map.model_dump(),
            "days": [
                {
                    "day_number": day.day_number,
                    "route": day.route,
                    "items": [
                        {
                            "type": item.type,
                            "title": item.title,
                            "location": item.location.model_dump() if item.location else None,
                            "time": item.time.model_dump() if item.time else None
                        }
                        for item in day.items
                    ]
                }
                for day in trip.days
            ]
        }


@app.get("/api/trips/{trip_id}/categories/{category}")
async def get_trip_category(trip_id: str, category: str):
    """Get trip items by category"""
    if trip_id != "sample":
        raise HTTPException(status_code=404, detail="Trip not found")
    
    if category == "transportation":
        return sample_trip.category_views.transportation
    elif category == "accommodations":
        return sample_trip.category_views.accommodations
    elif category == "visa":
        return sample_trip.category_views.visa_requirements
    else:
        raise HTTPException(status_code=400, detail="Invalid category")


@app.get("/api/user/{user_id}/trips")
async def get_user_trips(user_id: str):
    """Get all trips for a user"""
    return [sample_trip.model_dump()]


@app.get("/api/user/{telegram_user_id}/preferences")
async def get_user_preferences(telegram_user_id: str):
    """Get user preferences by Telegram user ID"""
    user_prefs = user_preference_service.get_user_preferences(telegram_user_id)
    if user_prefs:
        return user_prefs.model_dump()
    else:
        return {"user_id": telegram_user_id, "preferences": {}, "message": "No preferences found"}


@app.post("/api/user/{telegram_user_id}/preferences")
async def update_user_preferences(
    telegram_user_id: str, 
    preferences: dict,
    telegram_username: Optional[str] = None,
    first_name: Optional[str] = None,
    last_name: Optional[str] = None
):
    """Update user preferences by Telegram user ID"""
    user_prefs = user_preference_service.update_user_preferences(
        telegram_user_id=telegram_user_id,
        preferences=preferences,
        telegram_username=telegram_username,
        first_name=first_name,
        last_name=last_name
    )
    return {"status": "success", "message": "Preferences updated", "data": user_prefs.model_dump()}


@app.post("/api/user/{telegram_user_id}/preferences/tags")
async def add_custom_tag(telegram_user_id: str, tag: str):
    """Add a custom tag to user preferences"""
    success = user_preference_service.add_custom_tag(telegram_user_id, tag)
    if success:
        return {"status": "success", "message": f"Tag '{tag}' added"}
    else:
        return {"status": "error", "message": "Failed to add tag"}


@app.delete("/api/user/{telegram_user_id}/preferences/tags/{tag}")
async def remove_custom_tag(telegram_user_id: str, tag: str):
    """Remove a custom tag from user preferences"""
    success = user_preference_service.remove_custom_tag(telegram_user_id, tag)
    if success:
        return {"status": "success", "message": f"Tag '{tag}' removed"}
    else:
        return {"status": "error", "message": "Failed to remove tag"}


@app.get("/api/admin/preferences/statistics")
async def get_preference_statistics():
    """Get user preference statistics (admin endpoint)"""
    stats = user_preference_service.get_preference_statistics()
    return stats


@app.post("/api/trips/{trip_id}/update")
async def update_trip(trip_id: str, updates: dict):
    """Update trip (placeholder for future implementation)"""
    return {"message": "Update functionality coming in Phase 3"}


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
