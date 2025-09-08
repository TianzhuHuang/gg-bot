#!/usr/bin/env python3
"""
Test version of Trip Viewer without database dependency
"""
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
import json
import os
from datetime import datetime
from dotenv import load_dotenv
from app.utils.complete_sample_data import create_complete_sample_trip

# Load environment variables from .env file
load_dotenv()

# Custom JSON encoder for datetime objects
class DateTimeEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)

# Create FastAPI app
app = FastAPI(title="Waypal Trip Viewer - Test", version="1.0.0")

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

# Create complete sample trip data
sample_trip = create_complete_sample_trip()


@app.get("/", response_class=HTMLResponse)
async def index():
    """Main page - trip list"""
    return templates.TemplateResponse("trip_index.html", {"request": {}})


@app.get("/trip/{trip_id}", response_class=HTMLResponse)
async def view_trip(trip_id: str):
    """View specific trip"""
    if trip_id != "sample":
        raise HTTPException(status_code=404, detail="Trip not found")
    
    # Get Google Maps API Key from environment variable
    google_maps_api_key = os.getenv("GOOGLE_MAPS_API_KEY", "YOUR_GOOGLE_MAPS_API_KEY")
    
    return templates.TemplateResponse("trip_viewer.html", {
        "request": {},
        "trip": sample_trip,
        "google_maps_api_key": google_maps_api_key
    })


@app.get("/api/trips/{trip_id}")
async def get_trip_api(trip_id: str):
    """Get trip data as JSON"""
    if trip_id != "sample":
        raise HTTPException(status_code=404, detail="Trip not found")
    
    return sample_trip.model_dump()


@app.get("/api/trips/{trip_id}/map")
async def get_trip_map(trip_id: str):
    """Get trip map data"""
    if trip_id != "sample":
        raise HTTPException(status_code=404, detail="Trip not found")
    
    return {
        "overview_map": sample_trip.overview_map.dict(),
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
            for day in sample_trip.days
        ]
    }


@app.get("/api/user/{user_id}/trips")
async def get_user_trips(user_id: str):
    """Get all trips for a user"""
    trip_data = sample_trip.model_dump()
    return [{
        "trip_id": "sample",
        "trip_name": trip_data["trip_name"],
        "status": "active",
        "days_count": len(trip_data["days"]),
        "budget_per_person": trip_data["budget_per_person"],
        "departure_info": trip_data["departure_info"]
    }]


if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting Trip Viewer Test Server...")
    print("📱 Open http://localhost:8000 to view the trip index")
    print("🗺️  Open http://localhost:8000/trip/sample to view the sample trip")
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
