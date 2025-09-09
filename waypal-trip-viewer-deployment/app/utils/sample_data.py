"""
Sample data generator for testing the trip viewer system
"""
import uuid
from datetime import datetime
from app.models.enhanced_travel_plan import (
    EnhancedTravelPlan, TripDay, TripItem, DepartureInfo, OverviewMap,
    CategoryViews, UserPreference, TimeInfo, LocationInfo, RatingInfo,
    PriceInfo, BookingInfo, WeatherForecast, ItemType
)


def create_sample_trip() -> EnhancedTravelPlan:
    """Create a sample trip for testing"""
    
    # Create sample items for Day 1
    day1_items = [
        TripItem(
            item_id=str(uuid.uuid4()),
            type=ItemType.TRANSPORT,
            title="上海浦东国际机场 → 东京成田国际机场T2",
            time=TimeInfo(start="08:00", end="12:30", timezone="JST"),
            transport_info="国际航班 3h30m",
            price=PriceInfo(per_person="¥2,500", currency="CNY"),
            order_index=1
        ),
        TripItem(
            item_id=str(uuid.uuid4()),
            type=ItemType.TRANSPORT,
            title="成田机场 → 上野",
            time=TimeInfo(start="13:30", end="15:00", timezone="JST"),
            transport_info="成田特快 1h30m",
            price=PriceInfo(per_person="¥3,000", currency="JPY"),
            order_index=2
        ),
        TripItem(
            item_id=str(uuid.uuid4()),
            type=ItemType.ACTIVITY,
            title="上野恩赐公园",
            time=TimeInfo(start="15:30", end="17:00", timezone="JST"),
            location=LocationInfo(
                name="上野恩赐公园",
                address="东京都台东区上野公园",
                coordinates={"lat": 35.7167, "lng": 139.7733}
            ),
            rating=RatingInfo(google=4.2),
            price=PriceInfo(per_person="免费"),
            notes="樱花季节的著名赏樱地点",
            order_index=3
        ),
        TripItem(
            item_id=str(uuid.uuid4()),
            type=ItemType.MEAL,
            title="晚餐：上野居酒屋",
            time=TimeInfo(start="18:00", end="19:30", timezone="JST"),
            location=LocationInfo(
                name="上野居酒屋",
                address="东京都台东区上野",
                coordinates={"lat": 35.7167, "lng": 139.7733}
            ),
            rating=RatingInfo(google=4.0),
            price=PriceInfo(per_person="¥1,500", currency="JPY"),
            booking=BookingInfo(required=True, methods=["电话"], phone="+81-3-1234-5678"),
            notes="体验当地居酒屋文化",
            order_index=4
        ),
        TripItem(
            item_id=str(uuid.uuid4()),
            type=ItemType.HOTEL,
            title="入住：上野酒店",
            time=TimeInfo(start="20:00", end="22:00", timezone="JST"),
            location=LocationInfo(
                name="上野酒店",
                address="东京都台东区上野",
                coordinates={"lat": 35.7167, "lng": 139.7733}
            ),
            rating=RatingInfo(google=4.1),
            price=PriceInfo(per_person="¥8,000", currency="JPY"),
            booking=BookingInfo(required=True, methods=["官网", "携程"]),
            notes="距离上野站步行5分钟",
            order_index=5
        )
    ]
    
    # Create sample items for Day 2
    day2_items = [
        TripItem(
            item_id=str(uuid.uuid4()),
            type=ItemType.MEAL,
            title="早餐：酒店内",
            time=TimeInfo(start="08:00", end="09:00", timezone="JST"),
            location=LocationInfo(name="上野酒店"),
            price=PriceInfo(per_person="¥1,200", currency="JPY"),
            notes="日式和西式早餐",
            order_index=1
        ),
        TripItem(
            item_id=str(uuid.uuid4()),
            type=ItemType.ACTIVITY,
            title="明治神宫",
            time=TimeInfo(start="10:00", end="12:00", timezone="JST"),
            location=LocationInfo(
                name="明治神宫",
                address="东京都涩谷区代代木神园町",
                coordinates={"lat": 35.6762, "lng": 139.6993}
            ),
            rating=RatingInfo(google=4.3),
            price=PriceInfo(per_person="免费"),
            notes="东京最大的神社，体验传统日本文化",
            order_index=2
        ),
        TripItem(
            item_id=str(uuid.uuid4()),
            type=ItemType.MEAL,
            title="午餐：彩り寿司",
            time=TimeInfo(start="12:30", end="13:30", timezone="JST"),
            location=LocationInfo(
                name="彩り寿司",
                address="东京都涩谷区",
                coordinates={"lat": 35.6762, "lng": 139.6993}
            ),
            rating=RatingInfo(google=4.5),
            price=PriceInfo(per_person="¥2,000", currency="JPY"),
            booking=BookingInfo(required=True, methods=["电话"]),
            notes="新鲜寿司，需要提前预约",
            order_index=3
        ),
        TripItem(
            item_id=str(uuid.uuid4()),
            type=ItemType.ACTIVITY,
            title="涩谷十字路口 & SHIBUYA SKY展望台",
            time=TimeInfo(start="14:30", end="17:00", timezone="JST"),
            location=LocationInfo(
                name="SHIBUYA SKY",
                address="东京都涩谷区涩谷",
                coordinates={"lat": 35.6580, "lng": 139.7016}
            ),
            rating=RatingInfo(google=4.4),
            price=PriceInfo(per_person="¥2,000", currency="JPY"),
            booking=BookingInfo(required=True, methods=["官网"]),
            notes="俯瞰东京全景的最佳地点",
            order_index=4
        ),
        TripItem(
            item_id=str(uuid.uuid4()),
            type=ItemType.MEAL,
            title="晚餐：思い出横丁",
            time=TimeInfo(start="18:00", end="20:00", timezone="JST"),
            location=LocationInfo(
                name="思い出横丁",
                address="东京都新宿区西新宿",
                coordinates={"lat": 35.6938, "lng": 139.7034}
            ),
            rating=RatingInfo(google=4.2),
            price=PriceInfo(per_person="¥1,800", currency="JPY"),
            notes="体验东京夜生活文化",
            order_index=5
        )
    ]
    
    # Create sample items for Day 3
    day3_items = [
        TripItem(
            item_id=str(uuid.uuid4()),
            type=ItemType.MEAL,
            title="早餐：VIA INN NAGOYA EKIMAE TSUBAKICHO",
            time=TimeInfo(start="08:00", end="09:00", timezone="JST"),
            location=LocationInfo(name="酒店内"),
            rating=RatingInfo(google=3.8),
            price=PriceInfo(per_person="¥120", currency="JPY"),
            notes="有日式和西式早餐，除了三文鱼外还有丰富的白身鱼选择",
            order_index=1
        ),
        TripItem(
            item_id=str(uuid.uuid4()),
            type=ItemType.TRANSPORT,
            title="新宿 → 河口湖站",
            time=TimeInfo(start="09:30", end="12:20", timezone="JST"),
            transport_info="JR 2小时32分钟",
            price=PriceInfo(per_person="¥2,200", currency="JPY"),
            order_index=2
        ),
        TripItem(
            item_id=str(uuid.uuid4()),
            type=ItemType.ACTIVITY,
            title="抵达日本・河口湖",
            time=TimeInfo(start="12:20", end="12:30", timezone="JST"),
            location=LocationInfo(
                name="河口湖站",
                address="山梨县南都留郡富士河口湖町",
                coordinates={"lat": 35.4981, "lng": 138.7681}
            ),
            weather_forecast=WeatherForecast(temperature="19°C", condition="晴天", humidity="65%"),
            notes="预计当地19℃",
            order_index=3
        ),
        TripItem(
            item_id=str(uuid.uuid4()),
            type=ItemType.MEAL,
            title="午餐：ほうとう锅",
            time=TimeInfo(start="12:50", end="13:00", timezone="JST"),
            location=LocationInfo(
                name="ほうとう锅",
                address="山梨县南都留郡富士河口湖町",
                coordinates={"lat": 35.4981, "lng": 138.7681}
            ),
            rating=RatingInfo(google=3.6),
            price=PriceInfo(per_person="¥90", currency="JPY"),
            booking=BookingInfo(required=True, methods=["电话"]),
            notes="品鉴山梨名物，特色ナベ是当地人吃法",
            tags=["new"],
            order_index=4
        ),
        TripItem(
            item_id=str(uuid.uuid4()),
            type=ItemType.ACTIVITY,
            title="河口湖游船",
            time=TimeInfo(start="14:30", end="16:00", timezone="JST"),
            location=LocationInfo(
                name="河口湖",
                address="山梨县南都留郡富士河口湖町",
                coordinates={"lat": 35.4981, "lng": 138.7681}
            ),
            rating=RatingInfo(google=3.7),
            price=PriceInfo(per_person="免费"),
            notes="湖上看富士山，黄昏登顶，俯瞰湖光山色",
            tags=["new"],
            order_index=5
        ),
        TripItem(
            item_id=str(uuid.uuid4()),
            type=ItemType.ACTIVITY,
            title="忠灵塔",
            time=TimeInfo(start="16:20", end="17:30", timezone="JST"),
            location=LocationInfo(
                name="忠灵塔",
                address="山梨县南都留郡富士河口湖町",
                coordinates={"lat": 35.4981, "lng": 138.7681}
            ),
            rating=RatingInfo(google=4.0),
            price=PriceInfo(per_person="免费"),
            notes="拍摄'富士山+五重塔'经典画面。周四不开放",
            tags=["new"],
            order_index=6
        ),
        TripItem(
            item_id=str(uuid.uuid4()),
            type=ItemType.MEAL,
            title="晚餐：丸明 河口湖店",
            time=TimeInfo(start="18:30", end="20:00", timezone="JST"),
            location=LocationInfo(
                name="丸明 河口湖店",
                address="山梨县南都留郡富士河口湖町",
                coordinates={"lat": 35.4981, "lng": 138.7681}
            ),
            rating=RatingInfo(google=4.3),
            price=PriceInfo(per_person="¥220", currency="JPY"),
            booking=BookingInfo(
                required=True,
                methods=["官网预约", "Tabelog预约", "电话预约"],
                links={"官网": "https://maruaki.com", "电话": "+81-555-123-456"}
            ),
            notes="人气第一的烤肉店，很多明星专程打卡",
            order_index=7
        ),
        TripItem(
            item_id=str(uuid.uuid4()),
            type=ItemType.HOTEL,
            title="Relax Hotel Takayama Station",
            time=TimeInfo(start="20:10", end="22:20", timezone="JST"),
            location=LocationInfo(
                name="Relax Hotel Takayama Station",
                address="山梨县南都留郡富士河口湖町",
                coordinates={"lat": 35.4981, "lng": 138.7681}
            ),
            rating=RatingInfo(google=3.9),
            price=PriceInfo(per_person="¥660", currency="JPY"),
            booking=BookingInfo(
                required=True,
                methods=["携程", "飞猪"],
                links={"携程": "https://ctrip.com", "飞猪": "https://fliggy.com"}
            ),
            notes="距离JR车站很近，电视很大可以看Netflix",
            order_index=8
        )
    ]
    
    # Create days
    days = [
        TripDay(
            day_id=str(uuid.uuid4()),
            day_number=1,
            route="上海 → 东京",
            summary="抵达东京，游览上野公园，体验当地文化",
            todo_list=["航班时间确认", "晚餐餐厅预订", "酒店入住确认"],
            items=day1_items
        ),
        TripDay(
            day_id=str(uuid.uuid4()),
            day_number=2,
            route="东京",
            summary="明治神宫参拜，涩谷购物，体验东京夜生活",
            todo_list=["晚餐餐厅预订", "酒店入住确认"],
            items=day2_items
        ),
        TripDay(
            day_id=str(uuid.uuid4()),
            day_number=3,
            route="东京 → 河口湖",
            summary="前往河口湖，体验当地美食与游船，拍摄富士山经典画面",
            todo_list=["巴士票预订", "晚餐餐厅预订", "酒店入住确认"],
            items=day3_items
        )
    ]
    
    # Create user preferences
    user_preferences = UserPreference(
        user_id="user_123",
        preferences={
            "travel_style": ["亲子友好", "美食探索", "文化体验"],
            "budget_range": "中等预算",
            "accommodation_type": ["酒店"],
            "transport_preference": ["公共交通"],
            "dining_preference": ["当地美食", "米其林"],
            "activity_interests": ["历史古迹", "现代艺术", "自然风光"],
            "language_preference": ["中文", "英文"]
        },
        custom_tags=["摄影爱好者", "咖啡控"]
    )
    
    # Create trip
    trip = EnhancedTravelPlan(
        trip_id="trip_123",
        user_id="user_123",
        chat_id=123456789,
        trip_name="东京5日行程",
        budget_per_person="¥10,800",
        departure_info=DepartureInfo(
            departure_city="上海",
            departure_airport="PVG",
            arrival_airport="NRT",
            date="待定"
        ),
        overview_map=OverviewMap(
            route=["DAY1 上海→东京", "DAY2 东京", "DAY3 东京→河口湖"],
            coordinates={
                "day1": {"lat": 35.6762, "lng": 139.6503, "city": "东京"},
                "day2": {"lat": 35.6762, "lng": 139.6503, "city": "东京"},
                "day3": {"lat": 35.4981, "lng": 138.7681, "city": "河口湖"}
            }
        ),
        category_views=CategoryViews(),
        days=days,
        user_preferences=user_preferences,
        tags=["日本", "东京", "河口湖", "富士山"]
    )
    
    return trip


if __name__ == "__main__":
    # Test the sample data creation
    trip = create_sample_trip()
    print(f"Created sample trip: {trip.trip_name}")
    print(f"Trip has {len(trip.days)} days")
    print(f"Total items: {sum(len(day.items) for day in trip.days)}")
