from fastapi import FastAPI, HTTPException, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional, List
import logging
from app.services.database import database_service
from app.services.plan_storage import plan_storage
from app.services.file_storage import file_storage
from app.models.enhanced_travel_plan import EnhancedTravelPlan, TripSummary
from app.models.travel_plan import TravelPlan

logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(title="Waypal Trip Viewer", version="1.0.0")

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


async def get_trip_from_storage(trip_id: str):
    """Get trip from either database or plan_storage"""
    try:
        # First try database
        trip = await database_service.get_trip(trip_id)
        if trip:
            return trip
    except Exception as e:
        logger.warning(f"Database lookup failed for {trip_id}: {e}")
    
    # Fallback to plan_storage
    try:
        trip = plan_storage.get_plan(trip_id)
        if trip:
            return trip
    except Exception as e:
        logger.warning(f"Plan storage lookup failed for {trip_id}: {e}")
    
    # Final fallback to file_storage
    try:
        trip = file_storage.get_plan(trip_id)
        if trip:
            return trip
    except Exception as e:
        logger.warning(f"File storage lookup failed for {trip_id}: {e}")
    
    return None


@app.on_event("startup")
async def startup_event():
    """Initialize database on startup"""
    await database_service.initialize()


@app.on_event("shutdown")
async def shutdown_event():
    """Close database on shutdown"""
    await database_service.close()


@app.get("/", response_class=HTMLResponse)
async def index():
    """Main page - trip list"""
    return templates.TemplateResponse("trip_index.html", {"request": {}})


@app.get("/trip/{trip_id}", response_class=HTMLResponse)
async def view_trip(trip_id: str):
    """View specific trip"""
    trip = await get_trip_from_storage(trip_id)
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    
    return templates.TemplateResponse("trip_viewer.html", {
        "request": {},
        "trip": trip
    })


@app.get("/api/trips/{trip_id}")
async def get_trip_api(trip_id: str):
    """Get trip data as JSON"""
    trip = await get_trip_from_storage(trip_id)
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    
    return trip.dict()


@app.get("/api/trips/{trip_id}/map")
async def get_trip_map(trip_id: str):
    """Get trip map data"""
    trip = await get_trip_from_storage(trip_id)
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    
    # Handle different trip types
    if hasattr(trip, 'overview_map') and trip.overview_map:
        # EnhancedTravelPlan format
        return {
            "overview_map": trip.overview_map.dict(),
            "days": [
                {
                    "day_number": day.day_number,
                    "route": day.route,
                    "items": [
                        {
                            "type": item.type,
                            "title": item.title,
                            "location": item.location.dict() if item.location else None,
                            "time": item.time.dict() if item.time else None
                        }
                        for item in day.items
                    ]
                }
                for day in trip.days
            ]
        }
    else:
        # TravelPlan format - return basic structure
        return {
            "overview_map": {
                "center": {"lat": 35.6762, "lng": 139.6503},  # Tokyo default
                "zoom": 10
            },
            "days": []
        }


@app.get("/api/trips/{trip_id}/categories/{category}")
async def get_trip_category(trip_id: str, category: str):
    """Get trip items by category"""
    trip = await get_trip_from_storage(trip_id)
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    
    # Only EnhancedTravelPlan has category_views
    if hasattr(trip, 'category_views') and trip.category_views:
        if category == "transportation":
            return trip.category_views.transportation
        elif category == "accommodations":
            return trip.category_views.accommodations
        elif category == "visa":
            return trip.category_views.visa_requirements
        else:
            raise HTTPException(status_code=400, detail="Invalid category")
    else:
        # For basic TravelPlan, return empty data
        return []


@app.get("/api/user/{user_id}/trips")
async def get_user_trips(user_id: str):
    """Get all trips for a user"""
    trips = await database_service.get_user_trips(user_id)
    return [trip.dict() for trip in trips]


@app.post("/api/trips/{trip_id}/update")
async def update_trip(trip_id: str, updates: dict):
    """Update trip with new data"""
    try:
        # Get current trip
        current_trip = await get_trip_from_storage(trip_id)
        if not current_trip:
            raise HTTPException(status_code=404, detail="Trip not found")
        
        # Apply updates to trip
        updated_trip = await _apply_trip_updates(current_trip, updates)
        
        # Save updated trip - try database first, then plan_storage
        try:
            await database_service.save_trip(updated_trip)
        except Exception as db_error:
            logger.warning(f"Database save failed, using plan_storage: {db_error}")
            plan_storage.save_plan(updated_trip)
        
        # Log the update (only if database is available)
        try:
            from app.models.enhanced_travel_plan import TripUpdate
            from datetime import datetime
            
            trip_update = TripUpdate(
                trip_id=trip_id,
                update_type="manual_update",
                updates=updates,
                update_reason="User requested update via web interface",
                updated_by="web_user",
                timestamp=datetime.now()
            )
            await database_service.log_trip_update(trip_update)
        except Exception as log_error:
            logger.warning(f"Failed to log trip update: {log_error}")
        
        return {
            "status": "success",
            "message": "Trip updated successfully",
            "trip_id": trip_id,
            "version": getattr(updated_trip, 'version', 1)
        }
        
    except Exception as e:
        logger.error(f"Error updating trip {trip_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to update trip: {str(e)}")


async def _apply_trip_updates(trip, updates: dict):
    """Apply updates to trip object"""
    # This is a simplified implementation
    # In a real scenario, you would have more sophisticated update logic
    
    for field, value in updates.items():
        if hasattr(trip, field):
            setattr(trip, field, value)
    
    # Increment version
    if hasattr(trip, 'version'):
        trip.version += 1
    if hasattr(trip, 'updated_at'):
        from datetime import datetime
        trip.updated_at = datetime.now()
    
    return trip


@app.get("/debug/storage")
async def debug_storage():
    """Debug storage endpoint"""
    try:
        # Check file storage
        file_plans = list(file_storage.plans.values())
        file_count = len(file_plans)
        
        # Check plan storage
        plan_count = len(plan_storage.plans)
        
        return {
            "file_storage_count": file_count,
            "plan_storage_count": plan_count,
            "file_storage_plans": [{"id": p.id, "title": p.title} for p in file_plans]
        }
    except Exception as e:
        return {"error": str(e)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

