"""
Enhanced converter service for converting TravelPlan to EnhancedTravelPlan
with proper coordinates, ratings, and map data
"""
import logging
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
from app.models.travel_plan import TravelPlan, Activity, DayItinerary
from app.models.enhanced_travel_plan import (
    EnhancedTravelPlan, TripDay, TripItem, DepartureInfo, OverviewMap,
    CategoryViews, UserPreference, TimeInfo, LocationInfo, RatingInfo,
    PriceInfo, BookingInfo, WeatherForecast, ItemType
)
from app.services.geocoding_service import geocoding_service

logger = logging.getLogger(__name__)

# Location coordinates mapping for missing data
LOCATION_COORDINATES = {
    "千叶县浦安市": {"lat": 35.6361, "lng": 139.8883},  # 东京迪士尼乐园
    "港区台场": {"lat": 35.6300, "lng": 139.7800},      # 台场
    "港区": {"lat": 35.6581, "lng": 139.7516},          # 东京塔
    "千代田区": {"lat": 35.6981, "lng": 139.7731},      # 秋叶原
    "台东区浅草": {"lat": 35.7148, "lng": 139.7967},    # 浅草寺
    "东京羽田机场（HND）": {"lat": 35.6762, "lng": 139.6503},  # 羽田机场
    "涩谷区": {"lat": 35.6581, "lng": 139.7016},        # 涩谷
}


class EnhancedConverter:
    """Service for converting TravelPlan to EnhancedTravelPlan with enhanced data"""
    
    def __init__(self):
        self.geocoding = geocoding_service
    
    async def convert_travel_plan_to_enhanced(self, trip: TravelPlan) -> EnhancedTravelPlan:
        """Convert TravelPlan to EnhancedTravelPlan with enhanced data"""
        try:
            # Create days from structured itinerary
            days = await self._convert_itinerary_to_days(trip)
            
            # Create overview map with coordinates
            overview_map = await self._create_overview_map(trip, days)
            
            # Create category views
            category_views = self._create_category_views(days)
            
            # Create enhanced travel plan
            enhanced_trip = EnhancedTravelPlan(
                trip_id=trip.id,
                user_id=f"user_{trip.chat_id}",
                chat_id=trip.chat_id,
                trip_name=trip.title,
                budget_per_person=trip.total_budget_estimate,
                departure_info=self._create_departure_info(trip),
                overview_map=overview_map,
                category_views=category_views,
                days=days,
                status="active",
                version=1,
                created_at=trip.created_at,
                updated_at=datetime.now()
            )
            
            return enhanced_trip
            
        except Exception as e:
            logger.error(f"Error converting travel plan: {e}")
            # Return basic conversion as fallback
            return self._create_basic_enhanced_plan(trip)
    
    async def _convert_itinerary_to_days(self, trip: TravelPlan) -> List[TripDay]:
        """Convert itinerary to enhanced trip days"""
        days = []
        
        for day_itinerary in trip.itinerary:
            trip_items = []
            
            # Convert activities to TripItems
            for i, activity in enumerate(day_itinerary.activities):
                trip_item = await self._convert_activity_to_trip_item(activity, day_itinerary.day, i)
                trip_items.append(trip_item)
            
            # Create TripDay
            trip_day = TripDay(
                day_id=f"day_{day_itinerary.day}",
                day_number=day_itinerary.day,
                route=day_itinerary.theme,
                summary=day_itinerary.theme,
                todo_list=self._extract_todo_list(day_itinerary),
                items=trip_items,
                created_at=datetime.now()
            )
            days.append(trip_day)
        
        return days
    
    async def _convert_activity_to_trip_item(self, activity: Activity, day: int, index: int) -> TripItem:
        """Convert Activity to TripItem with enhanced data"""
        # Map activity type to ItemType
        item_type = self._map_activity_type(activity.type.value)
        
        # Parse time information
        time_info = self._parse_time_info(activity.duration)
        
        # Get location with coordinates
        location_info = await self._create_location_info(activity.location)
        
        # Create rating info (mock data for now)
        rating_info = self._create_rating_info(activity)
        
        # Parse price information
        price_info = self._parse_price_info(activity.cost)
        
        # Create booking info
        booking_info = self._create_booking_info(activity)
        
        # Create TripItem
        trip_item = TripItem(
            item_id=f"item_{day}_{index}",
            type=item_type,
            title=activity.name,
            time=time_info,
            location=location_info,
            rating=rating_info,
            price=price_info,
            booking=booking_info,
            notes=activity.tips,
            order_index=index
        )
        
        return trip_item
    
    def _map_activity_type(self, activity_type: str) -> ItemType:
        """Map activity type to ItemType enum"""
        type_mapping = {
            "sightseeing": ItemType.ACTIVITY,
            "cultural": ItemType.ACTIVITY,
            "food": ItemType.MEAL,
            "shopping": ItemType.ACTIVITY,
            "relaxation": ItemType.ACTIVITY,
            "adventure": ItemType.ACTIVITY,
            "nature": ItemType.ACTIVITY,
            "nightlife": ItemType.ACTIVITY,
            "transportation": ItemType.TRANSPORT
        }
        return type_mapping.get(activity_type, ItemType.ACTIVITY)
    
    def _parse_time_info(self, duration: str) -> Optional[TimeInfo]:
        """Parse duration string to TimeInfo"""
        if not duration:
            return None
        
        # Map common duration patterns to time ranges
        time_mapping = {
            "上午": ("09:00", "12:00"),
            "中午": ("12:00", "14:00"),
            "下午": ("14:00", "18:00"),
            "晚上": ("18:00", "21:00"),
            "全天": ("09:00", "18:00"),
            "1小时": ("09:00", "10:00"),
            "2小时": ("09:00", "11:00"),
            "3小时": ("09:00", "12:00"),
            "半天": ("09:00", "15:00")
        }
        
        start_time, end_time = time_mapping.get(duration, ("09:00", "18:00"))
        
        return TimeInfo(
            start=start_time,
            end=end_time,
            timezone="JST"
        )
    
    async def _create_location_info(self, location_name: str) -> Optional[LocationInfo]:
        """Create LocationInfo with coordinates"""
        if not location_name:
            return None
        
        # Get coordinates
        coordinates = await self.geocoding.get_coordinates(location_name)
        
        # Fix missing coordinates using our mapping
        if not coordinates and location_name in LOCATION_COORDINATES:
            coordinates = LOCATION_COORDINATES[location_name]
            logger.info(f"Fixed coordinates for {location_name}: {coordinates}")
        
        return LocationInfo(
            name=location_name,
            address=location_name,
            coordinates=coordinates,
            google_place_id=None,
            google_maps_url=None
        )
    
    def _create_rating_info(self, activity: Activity) -> Optional[RatingInfo]:
        """Create RatingInfo (mock data for now)"""
        # In production, you would fetch real ratings from Google Places API
        # For now, generate mock ratings based on activity type
        mock_ratings = {
            "sightseeing": 4.2,
            "cultural": 4.5,
            "food": 4.0,
            "shopping": 3.8,
            "relaxation": 4.3,
            "adventure": 4.1,
            "nature": 4.4,
            "nightlife": 3.9
        }
        
        rating = mock_ratings.get(activity.type.value, 4.0)
        
        return RatingInfo(
            google=rating,
            tripadvisor=None,
            yelp=None
        )
    
    def _parse_price_info(self, cost: str) -> Optional[PriceInfo]:
        """Parse cost string to PriceInfo"""
        if not cost or cost == "免费":
            return PriceInfo(per_person="免费", currency="JPY")
        
        # Extract currency and amount
        if "¥" in cost or "日元" in cost:
            currency = "JPY"
        elif "￥" in cost or "元" in cost:
            currency = "CNY"
        else:
            currency = "JPY"
        
        return PriceInfo(
            per_person=cost,
            currency=currency
        )
    
    def _create_booking_info(self, activity: Activity) -> Optional[BookingInfo]:
        """Create BookingInfo from activity"""
        return BookingInfo(
            required=activity.booking_required,
            methods=["官网", "携程", "飞猪"] if activity.booking_required else [],
            links={},
            phone=None
        )
    
    def _extract_todo_list(self, day_itinerary: DayItinerary) -> List[str]:
        """Extract todo list from day itinerary"""
        todos = []
        
        # Add booking requirements
        for activity in day_itinerary.activities:
            if activity.booking_required:
                todos.append(f"预订 {activity.name}")
        
        # Add meal planning
        if day_itinerary.meals:
            todos.append("确认餐厅预订")
        
        # Add transportation planning
        if day_itinerary.transportation:
            todos.append("确认交通安排")
        
        return todos
    
    async def _create_overview_map(self, trip: TravelPlan, days: List[TripDay]) -> OverviewMap:
        """Create overview map with coordinates"""
        # Extract unique locations from all days
        locations = set()
        for day in days:
            for item in day.items:
                if item.location and item.location.name:
                    locations.add(item.location.name)
        
        # Get coordinates for all locations
        coordinates = {}
        for i, location in enumerate(locations):
            coords = await self.geocoding.get_coordinates(location)
            if coords:
                coordinates[f"day_{i+1}"] = {
                    "lat": coords["lat"],
                    "lng": coords["lng"],
                    "city": location
                }
        
        # Create route list
        route = [day.route for day in days]
        
        return OverviewMap(
            route=route,
            coordinates=coordinates,
            route_polyline=None  # Could be generated from coordinates
        )
    
    def _create_category_views(self, days: List[TripDay]) -> CategoryViews:
        """Create category views from trip days"""
        # Initialize transportation with the expected format
        transportation = {
            "international_flights": [],
            "domestic_transport": [],
            "local_transport": []
        }
        
        accommodations = {
            "hotels": [],
            "hostels": [],
            "airbnb": []
        }
        
        for day in days:
            for item in day.items:
                if item.type == ItemType.TRANSPORT:
                    # Categorize transportation based on title and location
                    if "航班" in item.title or "机场" in item.title:
                        transportation["international_flights"].append(item)
                    elif "特快" in item.title or "地铁" in item.title or "电车" in item.title:
                        transportation["domestic_transport"].append(item)
                    else:
                        transportation["local_transport"].append(item)
                elif item.type == ItemType.HOTEL:
                    accommodations["hotels"].append(item)
        
        return CategoryViews(
            transportation=transportation,
            accommodations=accommodations,
            visa_requirements={}
        )
    
    def _create_departure_info(self, trip: TravelPlan) -> DepartureInfo:
        """Create departure info from trip"""
        return DepartureInfo(
            departure_city="上海",  # Default
            departure_airport="上海浦东国际机场",
            arrival_airport="东京羽田机场",
            date="待定"
        )
    
    def _create_basic_enhanced_plan(self, trip: TravelPlan) -> EnhancedTravelPlan:
        """Create basic enhanced plan as fallback"""
        return EnhancedTravelPlan(
            trip_id=trip.id,
            user_id=f"user_{trip.chat_id}",
            chat_id=trip.chat_id,
            trip_name=trip.title,
            budget_per_person=trip.total_budget_estimate,
            departure_info=DepartureInfo(
                departure_city="上海",
                departure_airport="上海浦东国际机场",
                arrival_airport="东京羽田机场",
                date="待定"
            ),
            overview_map=OverviewMap(
                route=[trip.destination],
                coordinates={},
                route_polyline=None
            ),
            category_views=CategoryViews(),
            days=[],
            status="active",
            version=1,
            created_at=trip.created_at,
            updated_at=datetime.now()
        )


# Global instance
enhanced_converter = EnhancedConverter()

