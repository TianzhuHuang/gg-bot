import logging
import asyncpg
import json
from typing import Dict, List, Optional, Any
from datetime import datetime
from app.models.enhanced_travel_plan import (
    EnhancedTravelPlan, TripSummary, TripUpdate, UserPreference,
    TripDay, TripItem, DepartureInfo, OverviewMap, CategoryViews
)
from app.config.settings import settings

logger = logging.getLogger(__name__)


class DatabaseService:
    """Database service for persistent storage of travel plans"""
    
    def __init__(self):
        self.pool: Optional[asyncpg.Pool] = None
        self.database_url = getattr(settings, 'database_url', 'postgresql://localhost/travelbot')
    
    async def initialize(self):
        """Initialize database connection pool"""
        try:
            self.pool = await asyncpg.create_pool(
                self.database_url,
                min_size=1,
                max_size=10,
                command_timeout=60
            )
            await self._create_tables()
            logger.info("Database connection pool initialized")
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            raise
    
    async def close(self):
        """Close database connection pool"""
        if self.pool:
            await self.pool.close()
            logger.info("Database connection pool closed")
    
    async def _create_tables(self):
        """Create database tables if they don't exist"""
        async with self.pool.acquire() as conn:
            # Users table
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id VARCHAR(50) PRIMARY KEY,
                    telegram_id BIGINT UNIQUE,
                    username VARCHAR(100),
                    first_name VARCHAR(100),
                    last_name VARCHAR(100),
                    preferences JSONB,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Trips table
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS trips (
                    trip_id VARCHAR(50) PRIMARY KEY,
                    user_id VARCHAR(50) REFERENCES users(user_id),
                    chat_id BIGINT,
                    trip_name VARCHAR(200),
                    budget_per_person VARCHAR(50),
                    departure_info JSONB,
                    overview_map JSONB,
                    category_views JSONB,
                    status VARCHAR(20) DEFAULT 'active',
                    version INTEGER DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Trip days table
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS trip_days (
                    day_id VARCHAR(50) PRIMARY KEY,
                    trip_id VARCHAR(50) REFERENCES trips(trip_id) ON DELETE CASCADE,
                    day_number INTEGER,
                    route VARCHAR(200),
                    summary TEXT,
                    todo_list JSONB,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Trip items table
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS trip_items (
                    item_id VARCHAR(50) PRIMARY KEY,
                    day_id VARCHAR(50) REFERENCES trip_days(day_id) ON DELETE CASCADE,
                    type VARCHAR(20),
                    title VARCHAR(200),
                    time JSONB,
                    location JSONB,
                    rating JSONB,
                    price JSONB,
                    booking JSONB,
                    tags JSONB,
                    weather_forecast JSONB,
                    notes TEXT,
                    transport_info TEXT,
                    order_index INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # User preference tags table
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS user_preference_tags (
                    tag_id VARCHAR(50) PRIMARY KEY,
                    user_id VARCHAR(50) REFERENCES users(user_id) ON DELETE CASCADE,
                    tag_category VARCHAR(50),
                    tag_value VARCHAR(100),
                    weight FLOAT DEFAULT 1.0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Trip updates table
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS trip_updates (
                    update_id VARCHAR(50) PRIMARY KEY,
                    trip_id VARCHAR(50) REFERENCES trips(trip_id) ON DELETE CASCADE,
                    update_type VARCHAR(50),
                    updates JSONB,
                    update_reason TEXT,
                    updated_by VARCHAR(50),
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create indexes
            await conn.execute("CREATE INDEX IF NOT EXISTS idx_trips_user_id ON trips(user_id)")
            await conn.execute("CREATE INDEX IF NOT EXISTS idx_trips_chat_id ON trips(chat_id)")
            await conn.execute("CREATE INDEX IF NOT EXISTS idx_trip_days_trip_id ON trip_days(trip_id)")
            await conn.execute("CREATE INDEX IF NOT EXISTS idx_trip_items_day_id ON trip_items(day_id)")
            await conn.execute("CREATE INDEX IF NOT EXISTS idx_user_preferences_user_id ON user_preference_tags(user_id)")
            
            logger.info("Database tables created successfully")
    
    async def save_trip(self, trip: EnhancedTravelPlan) -> str:
        """Save a travel plan to database"""
        async with self.pool.acquire() as conn:
            async with conn.transaction():
                # Save or update user
                await conn.execute("""
                    INSERT INTO users (user_id, telegram_id, username, first_name, last_name, preferences, updated_at)
                    VALUES ($1, $2, $3, $4, $5, $6, $7)
                    ON CONFLICT (user_id) DO UPDATE SET
                        telegram_id = EXCLUDED.telegram_id,
                        username = EXCLUDED.username,
                        first_name = EXCLUDED.first_name,
                        last_name = EXCLUDED.last_name,
                        preferences = EXCLUDED.preferences,
                        updated_at = EXCLUDED.updated_at
                """, 
                trip.user_id, 
                trip.chat_id,  # Using chat_id as telegram_id for now
                None, None, None, 
                json.dumps(trip.user_preferences.dict() if trip.user_preferences else {}),
                datetime.now()
                )
                
                # Save trip
                await conn.execute("""
                    INSERT INTO trips (trip_id, user_id, chat_id, trip_name, budget_per_person, 
                                     departure_info, overview_map, category_views, status, version, updated_at)
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                    ON CONFLICT (trip_id) DO UPDATE SET
                        trip_name = EXCLUDED.trip_name,
                        budget_per_person = EXCLUDED.budget_per_person,
                        departure_info = EXCLUDED.departure_info,
                        overview_map = EXCLUDED.overview_map,
                        category_views = EXCLUDED.category_views,
                        status = EXCLUDED.status,
                        version = EXCLUDED.version + 1,
                        updated_at = EXCLUDED.updated_at
                """,
                trip.trip_id, trip.user_id, trip.chat_id, trip.trip_name, trip.budget_per_person,
                json.dumps(trip.departure_info.dict()), json.dumps(trip.overview_map.dict()),
                json.dumps(trip.category_views.dict()), trip.status, trip.version, datetime.now()
                )
                
                # Delete existing days and items
                await conn.execute("DELETE FROM trip_items WHERE day_id IN (SELECT day_id FROM trip_days WHERE trip_id = $1)", trip.trip_id)
                await conn.execute("DELETE FROM trip_days WHERE trip_id = $1", trip.trip_id)
                
                # Save days and items
                for day in trip.days:
                    await conn.execute("""
                        INSERT INTO trip_days (day_id, trip_id, day_number, route, summary, todo_list)
                        VALUES ($1, $2, $3, $4, $5, $6)
                    """, day.day_id, trip.trip_id, day.day_number, day.route, day.summary, json.dumps(day.todo_list))
                    
                    for item in day.items:
                        await conn.execute("""
                            INSERT INTO trip_items (item_id, day_id, type, title, time, location, rating, 
                                                  price, booking, tags, weather_forecast, notes, transport_info, order_index)
                            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14)
                        """,
                        item.item_id, day.day_id, item.type.value, item.title,
                        json.dumps(item.time.dict()) if item.time else None,
                        json.dumps(item.location.dict()) if item.location else None,
                        json.dumps(item.rating.dict()) if item.rating else None,
                        json.dumps(item.price.dict()) if item.price else None,
                        json.dumps(item.booking.dict()) if item.booking else None,
                        json.dumps(item.tags),
                        json.dumps(item.weather_forecast.dict()) if item.weather_forecast else None,
                        item.notes, item.transport_info, item.order_index
                        )
                
                logger.info(f"Saved trip {trip.trip_id} to database")
                return trip.trip_id
    
    async def get_trip(self, trip_id: str) -> Optional[EnhancedTravelPlan]:
        """Get a travel plan by ID"""
        async with self.pool.acquire() as conn:
            # Get trip basic info
            trip_row = await conn.fetchrow("SELECT * FROM trips WHERE trip_id = $1", trip_id)
            if not trip_row:
                return None
            
            # Get days
            day_rows = await conn.fetch("SELECT * FROM trip_days WHERE trip_id = $1 ORDER BY day_number", trip_id)
            days = []
            
            for day_row in day_rows:
                # Get items for this day
                item_rows = await conn.fetch("SELECT * FROM trip_items WHERE day_id = $1 ORDER BY order_index", day_row['day_id'])
                items = []
                
                for item_row in item_rows:
                    item = TripItem(
                        item_id=item_row['item_id'],
                        type=item_row['type'],
                        title=item_row['title'],
                        time=json.loads(item_row['time']) if item_row['time'] else None,
                        location=json.loads(item_row['location']) if item_row['location'] else None,
                        rating=json.loads(item_row['rating']) if item_row['rating'] else None,
                        price=json.loads(item_row['price']) if item_row['price'] else None,
                        booking=json.loads(item_row['booking']) if item_row['booking'] else None,
                        tags=json.loads(item_row['tags']) if item_row['tags'] else [],
                        weather_forecast=json.loads(item_row['weather_forecast']) if item_row['weather_forecast'] else None,
                        notes=item_row['notes'],
                        transport_info=item_row['transport_info'],
                        order_index=item_row['order_index']
                    )
                    items.append(item)
                
                day = TripDay(
                    day_id=day_row['day_id'],
                    day_number=day_row['day_number'],
                    route=day_row['route'],
                    summary=day_row['summary'],
                    todo_list=json.loads(day_row['todo_list']) if day_row['todo_list'] else [],
                    items=items,
                    created_at=day_row['created_at']
                )
                days.append(day)
            
            # Get user preferences
            user_row = await conn.fetchrow("SELECT preferences FROM users WHERE user_id = $1", trip_row['user_id'])
            user_preferences = None
            if user_row and user_row['preferences']:
                user_preferences = UserPreference(**json.loads(user_row['preferences']))
            
            # Build trip object
            trip = EnhancedTravelPlan(
                trip_id=trip_row['trip_id'],
                user_id=trip_row['user_id'],
                chat_id=trip_row['chat_id'],
                trip_name=trip_row['trip_name'],
                budget_per_person=trip_row['budget_per_person'],
                departure_info=DepartureInfo(**json.loads(trip_row['departure_info'])),
                overview_map=OverviewMap(**json.loads(trip_row['overview_map'])),
                category_views=CategoryViews(**json.loads(trip_row['category_views'])),
                days=days,
                user_preferences=user_preferences,
                status=trip_row['status'],
                version=trip_row['version'],
                created_at=trip_row['created_at'],
                updated_at=trip_row['updated_at']
            )
            
            return trip
    
    async def get_user_trips(self, user_id: str) -> List[TripSummary]:
        """Get all trips for a user"""
        async with self.pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT trip_id, trip_name, budget_per_person, departure_info, status, 
                       created_at, updated_at, COUNT(td.day_id) as days_count
                FROM trips t
                LEFT JOIN trip_days td ON t.trip_id = td.trip_id
                WHERE t.user_id = $1
                GROUP BY t.trip_id, t.trip_name, t.budget_per_person, t.departure_info, 
                         t.status, t.created_at, t.updated_at
                ORDER BY t.updated_at DESC
            """, user_id)
            
            trips = []
            for row in rows:
                trip = TripSummary(
                    trip_id=row['trip_id'],
                    trip_name=row['trip_name'],
                    budget_per_person=row['budget_per_person'],
                    departure_info=DepartureInfo(**json.loads(row['departure_info'])),
                    days_count=row['days_count'],
                    status=row['status'],
                    created_at=row['created_at'],
                    updated_at=row['updated_at']
                )
                trips.append(trip)
            
            return trips
    
    async def update_user_preferences(self, user_id: str, preferences: UserPreference) -> bool:
        """Update user preferences"""
        async with self.pool.acquire() as conn:
            await conn.execute("""
                UPDATE users 
                SET preferences = $1, updated_at = $2
                WHERE user_id = $3
            """, json.dumps(preferences.dict()), datetime.now(), user_id)
            
            logger.info(f"Updated preferences for user {user_id}")
            return True
    
    async def log_trip_update(self, update: TripUpdate) -> bool:
        """Log a trip update"""
        async with self.pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO trip_updates (update_id, trip_id, update_type, updates, update_reason, updated_by, timestamp)
                VALUES ($1, $2, $3, $4, $5, $6, $7)
            """, 
            f"{update.trip_id}_{int(update.timestamp.timestamp())}",
            update.trip_id, update.update_type, json.dumps(update.updates),
            update.update_reason, update.updated_by, update.timestamp
            )
            
            logger.info(f"Logged update for trip {update.trip_id}")
            return True


# Global database service instance
database_service = DatabaseService()

