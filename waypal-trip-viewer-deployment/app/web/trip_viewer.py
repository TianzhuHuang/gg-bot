from fastapi import FastAPI, HTTPException, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional, List
import logging
from app.services.database import database_service
from app.models.enhanced_travel_plan import EnhancedTravelPlan, TripSummary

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
    trip = await database_service.get_trip(trip_id)
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    
    return templates.TemplateResponse("trip_viewer.html", {
        "request": {},
        "trip": trip
    })


@app.get("/api/trips/{trip_id}")
async def get_trip_api(trip_id: str):
    """Get trip data as JSON"""
    trip = await database_service.get_trip(trip_id)
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    
    return trip.dict()


@app.get("/api/trips/{trip_id}/map")
async def get_trip_map(trip_id: str):
    """Get trip map data"""
    trip = await database_service.get_trip(trip_id)
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    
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


@app.get("/api/trips/{trip_id}/categories/{category}")
async def get_trip_category(trip_id: str, category: str):
    """Get trip items by category"""
    trip = await database_service.get_trip(trip_id)
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    
    if category == "transportation":
        return trip.category_views.transportation
    elif category == "accommodations":
        return trip.category_views.accommodations
    elif category == "visa":
        return trip.category_views.visa_requirements
    else:
        raise HTTPException(status_code=400, detail="Invalid category")


@app.get("/api/user/{user_id}/trips")
async def get_user_trips(user_id: str):
    """Get all trips for a user"""
    trips = await database_service.get_user_trips(user_id)
    return [trip.dict() for trip in trips]


@app.post("/api/trips/{trip_id}/update")
async def update_trip(trip_id: str, updates: dict):
    """Update trip (placeholder for future implementation)"""
    # This will be implemented in Phase 3
    return {"message": "Update functionality coming in Phase 3"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
