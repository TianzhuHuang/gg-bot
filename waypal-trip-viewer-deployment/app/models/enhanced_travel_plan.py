from typing import List, Optional, Dict, Any, Union
from datetime import datetime, date
from pydantic import BaseModel, Field
from enum import Enum


class ItemType(str, Enum):
    ACTIVITY = "activity"
    MEAL = "meal"
    TRANSPORT = "transport"
    HOTEL = "hotel"
    VISA = "visa"


class UserPreferenceCategory(str, Enum):
    TRAVEL_STYLE = "travel_style"
    BUDGET_RANGE = "budget_range"
    ACCOMMODATION_TYPE = "accommodation_type"
    TRANSPORT_PREFERENCE = "transport_preference"
    DINING_PREFERENCE = "dining_preference"
    ACTIVITY_INTERESTS = "activity_interests"
    ACCESSIBILITY_NEEDS = "accessibility_needs"
    LANGUAGE_PREFERENCE = "language_preference"


class TimeInfo(BaseModel):
    start: str = Field(..., description="Start time (HH:MM format)")
    end: str = Field(..., description="End time (HH:MM format)")
    timezone: str = Field(default="JST", description="Timezone")


class LocationInfo(BaseModel):
    name: str = Field(..., description="Location name")
    address: Optional[str] = Field(None, description="Full address")
    coordinates: Optional[Dict[str, float]] = Field(None, description="Latitude and longitude")
    google_place_id: Optional[str] = Field(None, description="Google Place ID")
    google_maps_url: Optional[str] = Field(None, description="Google Maps URL")


class RatingInfo(BaseModel):
    google: Optional[float] = Field(None, description="Google rating")
    tripadvisor: Optional[float] = Field(None, description="TripAdvisor rating")
    yelp: Optional[float] = Field(None, description="Yelp rating")


class PriceInfo(BaseModel):
    per_person: Optional[str] = Field(None, description="Price per person")
    total: Optional[str] = Field(None, description="Total price")
    currency: str = Field(default="JPY", description="Currency code")


class BookingInfo(BaseModel):
    required: bool = Field(default=False, description="Whether booking is required")
    methods: List[str] = Field(default_factory=list, description="Available booking methods")
    links: Dict[str, str] = Field(default_factory=dict, description="Booking links")
    phone: Optional[str] = Field(None, description="Phone number for booking")


class WeatherForecast(BaseModel):
    temperature: Optional[str] = Field(None, description="Temperature")
    condition: Optional[str] = Field(None, description="Weather condition")
    humidity: Optional[str] = Field(None, description="Humidity")
    wind_speed: Optional[str] = Field(None, description="Wind speed")


class TripItem(BaseModel):
    item_id: str = Field(..., description="Unique item identifier")
    type: ItemType = Field(..., description="Item type")
    title: str = Field(..., description="Item title")
    time: Optional[TimeInfo] = Field(None, description="Time information")
    location: Optional[LocationInfo] = Field(None, description="Location information")
    rating: Optional[RatingInfo] = Field(None, description="Rating information")
    price: Optional[PriceInfo] = Field(None, description="Price information")
    booking: Optional[BookingInfo] = Field(None, description="Booking information")
    tags: List[str] = Field(default_factory=list, description="Item tags")
    weather_forecast: Optional[WeatherForecast] = Field(None, description="Weather forecast")
    notes: Optional[str] = Field(None, description="Additional notes")
    transport_info: Optional[str] = Field(None, description="Transportation details")
    order_index: int = Field(default=0, description="Display order")


class TripDay(BaseModel):
    day_id: str = Field(..., description="Unique day identifier")
    day_number: int = Field(..., description="Day number")
    route: str = Field(..., description="Route description (e.g., '东京 → 河口湖')")
    summary: str = Field(..., description="Day summary")
    todo_list: List[str] = Field(default_factory=list, description="Items to be confirmed")
    items: List[TripItem] = Field(default_factory=list, description="Day activities")
    created_at: datetime = Field(default_factory=datetime.now)


class DepartureInfo(BaseModel):
    departure_city: str = Field(..., description="Departure city")
    departure_airport: str = Field(..., description="Departure airport code")
    arrival_airport: str = Field(..., description="Arrival airport code")
    date: str = Field(..., description="Departure date")
    flight_info: Optional[Dict[str, Any]] = Field(None, description="Flight details")


class OverviewMap(BaseModel):
    route: List[str] = Field(..., description="Route description list")
    coordinates: Dict[str, Dict[str, Any]] = Field(default_factory=dict, description="Day coordinates")
    route_polyline: Optional[str] = Field(None, description="Encoded polyline for route")


class CategoryViews(BaseModel):
    transportation: Dict[str, List[TripItem]] = Field(default_factory=dict, description="Transportation items by type")
    accommodations: Dict[str, List[TripItem]] = Field(default_factory=dict, description="Accommodation items by type")
    visa_requirements: Dict[str, Any] = Field(default_factory=dict, description="Visa requirements")


class UserPreference(BaseModel):
    user_id: str = Field(..., description="Telegram user ID")
    telegram_username: Optional[str] = Field(None, description="Telegram username")
    first_name: Optional[str] = Field(None, description="User first name")
    last_name: Optional[str] = Field(None, description="User last name")
    preferences: Dict[str, Union[List[str], str]] = Field(default_factory=dict, description="User preferences by category")
    custom_tags: List[str] = Field(default_factory=list, description="Custom user tags")
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class EnhancedTravelPlan(BaseModel):
    trip_id: str = Field(..., description="Unique trip identifier")
    user_id: str = Field(..., description="User identifier")
    chat_id: int = Field(..., description="Chat identifier")
    
    # Basic trip information
    trip_name: str = Field(..., description="Trip title")
    budget_per_person: str = Field(..., description="Budget per person")
    departure_info: DepartureInfo = Field(..., description="Departure information")
    
    # Map and overview
    overview_map: OverviewMap = Field(..., description="Map overview data")
    category_views: CategoryViews = Field(default_factory=CategoryViews, description="Category views")
    
    # Daily itinerary
    days: List[TripDay] = Field(..., description="Daily itinerary")
    
    # User preferences
    user_preferences: Optional[UserPreference] = Field(None, description="User preferences")
    
    # Metadata
    status: str = Field(default="active", description="Trip status")
    version: int = Field(default=1, description="Plan version")
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    
    # Tags and notes
    tags: List[str] = Field(default_factory=list, description="Trip tags")
    notes: Optional[str] = Field(None, description="Additional notes")


class TripSummary(BaseModel):
    """Lightweight trip summary for listings"""
    trip_id: str
    trip_name: str
    budget_per_person: str
    departure_info: DepartureInfo
    days_count: int
    status: str
    created_at: datetime
    updated_at: datetime


class TripUpdate(BaseModel):
    """Model for trip updates/modifications"""
    trip_id: str = Field(..., description="Trip identifier")
    update_type: str = Field(..., description="Type of update")
    updates: Dict[str, Any] = Field(..., description="Update data")
    update_reason: str = Field(..., description="Reason for update")
    updated_by: str = Field(..., description="User who made the update")
    timestamp: datetime = Field(default_factory=datetime.now)
