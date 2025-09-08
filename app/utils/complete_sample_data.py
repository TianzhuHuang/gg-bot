"""
Complete sample data generator for testing all UI elements
"""
import uuid
from datetime import datetime
from app.models.enhanced_travel_plan import (
    EnhancedTravelPlan, TripDay, TripItem, DepartureInfo, OverviewMap,
    CategoryViews, UserPreference, TimeInfo, LocationInfo, RatingInfo,
    PriceInfo, BookingInfo, WeatherForecast, ItemType
)


def create_complete_sample_trip() -> EnhancedTravelPlan:
    """Create a complete sample trip with all UI elements"""
    
    # Create comprehensive items for Day 1
    day1_items = [
        TripItem(
            item_id=str(uuid.uuid4()),
            type=ItemType.TRANSPORT,
            title="上海浦东国际机场 → 东京成田国际机场T2",
            time=TimeInfo(start="08:00", end="12:30", timezone="JST"),
            transport_info="国际航班 3h30m",
            price=PriceInfo(per_person="¥2,500", currency="CNY"),
            booking=BookingInfo(
                required=True,
                methods=["官网", "携程", "飞猪"],
                links={"官网": "https://jal.co.jp", "携程": "https://ctrip.com"}
            ),
            notes="建议提前2小时到达机场",
            order_index=1
        ),
        TripItem(
            item_id=str(uuid.uuid4()),
            type=ItemType.TRANSPORT,
            title="成田机场 → 上野",
            time=TimeInfo(start="13:30", end="15:00", timezone="JST"),
            transport_info="成田特快 1h30m",
            price=PriceInfo(per_person="¥3,000", currency="JPY"),
            booking=BookingInfo(required=True, methods=["现场购票"]),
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
                coordinates={"lat": 35.7167, "lng": 139.7733},
                google_place_id="ChIJ...",
                google_maps_url="https://maps.google.com/..."
            ),
            rating=RatingInfo(google=4.2, tripadvisor=4.1),
            price=PriceInfo(per_person="免费"),
            notes="樱花季节的著名赏樱地点，建议3-4月前往",
            tags=["樱花", "公园", "免费"],
            weather_forecast=WeatherForecast(temperature="18°C", condition="晴天", humidity="60%"),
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
            rating=RatingInfo(google=4.0, yelp=4.2),
            price=PriceInfo(per_person="¥1,500", currency="JPY"),
            booking=BookingInfo(required=True, methods=["电话"], phone="+81-3-1234-5678"),
            notes="体验当地居酒屋文化，推荐清酒和烤串",
            tags=["居酒屋", "当地美食", "清酒"],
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
            rating=RatingInfo(google=4.1, tripadvisor=4.0),
            price=PriceInfo(per_person="¥8,000", currency="JPY"),
            booking=BookingInfo(
                required=True,
                methods=["官网", "携程", "Booking"],
                links={"官网": "https://ueno-hotel.com", "携程": "https://ctrip.com"}
            ),
            notes="距离上野站步行5分钟，房间干净整洁",
            tags=["酒店", "交通便利", "干净"],
            order_index=5
        )
    ]
    
    # Create comprehensive items for Day 2
    day2_items = [
        TripItem(
            item_id=str(uuid.uuid4()),
            type=ItemType.MEAL,
            title="早餐：酒店内",
            time=TimeInfo(start="08:00", end="09:00", timezone="JST"),
            location=LocationInfo(name="上野酒店"),
            rating=RatingInfo(google=3.8),
            price=PriceInfo(per_person="¥1,200", currency="JPY"),
            notes="日式和西式早餐，新鲜美味",
            tags=["早餐", "酒店", "日式"],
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
            rating=RatingInfo(google=4.3, tripadvisor=4.4),
            price=PriceInfo(per_person="免费"),
            notes="东京最大的神社，体验传统日本文化，可以求签祈福",
            tags=["神社", "传统文化", "免费", "祈福"],
            weather_forecast=WeatherForecast(temperature="20°C", condition="多云", humidity="65%"),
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
            rating=RatingInfo(google=4.5, tripadvisor=4.6),
            price=PriceInfo(per_person="¥2,000", currency="JPY"),
            booking=BookingInfo(required=True, methods=["电话"], phone="+81-3-2345-6789"),
            notes="新鲜寿司，需要提前预约，推荐金枪鱼和鲑鱼",
            tags=["寿司", "日式料理", "需要预约", "新鲜"],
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
            rating=RatingInfo(google=4.4, tripadvisor=4.5),
            price=PriceInfo(per_person="¥2,000", currency="JPY"),
            booking=BookingInfo(
                required=True,
                methods=["官网", "现场购票"],
                links={"官网": "https://shibuya-scramble-square.com"}
            ),
            notes="俯瞰东京全景的最佳地点，建议黄昏时分前往",
            tags=["展望台", "东京全景", "摄影", "黄昏"],
            weather_forecast=WeatherForecast(temperature="22°C", condition="晴天", humidity="55%"),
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
            rating=RatingInfo(google=4.2, yelp=4.3),
            price=PriceInfo(per_person="¥1,800", currency="JPY"),
            notes="体验东京夜生活文化，推荐烤鸡肉串和啤酒",
            tags=["夜生活", "烤串", "啤酒", "当地文化"],
            order_index=5
        )
    ]
    
    # Create comprehensive items for Day 3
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
            tags=["早餐", "日式", "西式", "丰富"],
            order_index=1
        ),
        TripItem(
            item_id=str(uuid.uuid4()),
            type=ItemType.TRANSPORT,
            title="新宿 → 河口湖站",
            time=TimeInfo(start="09:30", end="12:20", timezone="JST"),
            transport_info="JR 2小时32分钟",
            price=PriceInfo(per_person="¥2,200", currency="JPY"),
            booking=BookingInfo(required=True, methods=["现场购票", "官网"]),
            notes="建议提前购买车票，座位有限",
            tags=["JR", "长途", "需要预订"],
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
            notes="预计当地19℃，天气晴朗，适合户外活动",
            tags=["抵达", "河口湖", "富士山"],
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
            rating=RatingInfo(google=3.6, tripadvisor=3.8),
            price=PriceInfo(per_person="¥90", currency="JPY"),
            booking=BookingInfo(required=True, methods=["电话"], phone="+81-555-123-456"),
            notes="品鉴山梨名物，特色ナベ是当地人吃法",
            tags=["new", "当地美食", "山梨名物", "特色"],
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
            rating=RatingInfo(google=3.7, tripadvisor=3.9),
            price=PriceInfo(per_person="免费"),
            notes="湖上看富士山，黄昏登顶，俯瞰湖光山色",
            tags=["new", "游船", "富士山", "湖景", "免费"],
            weather_forecast=WeatherForecast(temperature="19°C", condition="晴天", humidity="65%"),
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
            rating=RatingInfo(google=4.0, tripadvisor=4.2),
            price=PriceInfo(per_person="免费"),
            notes="拍摄'富士山+五重塔'经典画面。周四不开放",
            tags=["new", "忠灵塔", "富士山", "摄影", "经典"],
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
            rating=RatingInfo(google=4.3, tripadvisor=4.4),
            price=PriceInfo(per_person="¥220", currency="JPY"),
            booking=BookingInfo(
                required=True,
                methods=["官网预约", "Tabelog预约", "电话预约"],
                links={"官网": "https://maruaki.com", "电话": "+81-555-123-456"}
            ),
            notes="人气第一的烤肉店，很多明星专程打卡",
            tags=["烤肉", "人气", "明星", "需要预约"],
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
            rating=RatingInfo(google=3.9, tripadvisor=4.0),
            price=PriceInfo(per_person="¥660", currency="JPY"),
            booking=BookingInfo(
                required=True,
                methods=["携程", "飞猪"],
                links={"携程": "https://ctrip.com", "飞猪": "https://fliggy.com"}
            ),
            notes="距离JR车站很近，电视很大可以看Netflix",
            tags=["酒店", "交通便利", "Netflix", "舒适"],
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
        ),
        TripDay(
            day_id=str(uuid.uuid4()),
            day_number=4,
            route="河口湖 → 东京",
            summary="返回东京，银座购物，体验高端日式料理",
            todo_list=["返程车票", "购物清单", "晚餐预订"],
            items=[
                TripItem(
                    item_id=str(uuid.uuid4()),
                    type=ItemType.TRANSPORT,
                    title="河口湖 → 东京",
                    time=TimeInfo(start="09:00", end="11:30", timezone="JST"),
                    transport_info="JR 2小时30分钟",
                    price=PriceInfo(per_person="¥2,200", currency="JPY"),
                    order_index=1
                ),
                TripItem(
                    item_id=str(uuid.uuid4()),
                    type=ItemType.ACTIVITY,
                    title="银座购物",
                    time=TimeInfo(start="14:00", end="17:00", timezone="JST"),
                    location=LocationInfo(
                        name="银座",
                        address="东京都中央区银座",
                        coordinates={"lat": 35.6719, "lng": 139.7653}
                    ),
                    notes="高端购物区，推荐购买化妆品和电子产品",
                    tags=["购物", "高端", "化妆品"],
                    order_index=2
                )
            ]
        ),
        TripDay(
            day_id=str(uuid.uuid4()),
            day_number=5,
            route="东京 → 上海",
            summary="最后一天，浅草寺祈福，返回上海",
            todo_list=["退房", "机场交通", "免税店购物"],
            items=[
                TripItem(
                    item_id=str(uuid.uuid4()),
                    type=ItemType.ACTIVITY,
                    title="浅草寺",
                    time=TimeInfo(start="09:00", end="11:00", timezone="JST"),
                    location=LocationInfo(
                        name="浅草寺",
                        address="东京都台东区浅草",
                        coordinates={"lat": 35.7148, "lng": 139.7967}
                    ),
                    rating=RatingInfo(google=4.3),
                    price=PriceInfo(per_person="免费"),
                    notes="东京最古老的寺庙，可以求签祈福",
                    tags=["寺庙", "祈福", "古老", "免费"],
                    order_index=1
                ),
                TripItem(
                    item_id=str(uuid.uuid4()),
                    type=ItemType.TRANSPORT,
                    title="东京 → 上海",
                    time=TimeInfo(start="15:00", end="18:30", timezone="JST"),
                    transport_info="国际航班 3h30m",
                    price=PriceInfo(per_person="¥2,500", currency="CNY"),
                    order_index=2
                )
            ]
        )
    ]
    
    # Create comprehensive category views
    category_views = CategoryViews(
        transportation={
            "international_flights": [
                day1_items[0],  # 上海→东京
                days[4].items[1]  # 东京→上海
            ],
            "domestic_transport": [
                day1_items[1],  # 成田→上野
                day3_items[1],  # 新宿→河口湖
                days[3].items[0],  # 河口湖→东京
            ],
            "local_transport": []
        },
        accommodations={
            "hotels": [
                day1_items[4],  # 上野酒店
                day3_items[7],  # Relax Hotel
            ],
            "hostels": [],
            "airbnb": []
        },
        visa_requirements={
            "documents_needed": ["护照", "签证申请表", "照片", "行程单"],
            "processing_time": "5-7工作日",
            "cost": "¥200/人",
            "notes": "需要提前申请，建议提前1个月准备"
        }
    )
    
    # Create comprehensive user preferences
    user_preferences = UserPreference(
        user_id="user_123",
        preferences={
            "travel_style": ["亲子友好", "美食探索", "文化体验", "自然风光"],
            "budget_range": "中等预算",
            "accommodation_type": ["酒店"],
            "transport_preference": ["公共交通"],
            "dining_preference": ["当地美食", "米其林", "街头小吃"],
            "activity_interests": ["历史古迹", "现代艺术", "自然风光", "购物"],
            "accessibility_needs": ["无障碍设施"],
            "language_preference": ["中文", "英文", "日文"]
        },
        custom_tags=["摄影爱好者", "咖啡控", "夜生活", "购物狂"]
    )
    
    # Create comprehensive trip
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
            date="待定",
            flight_info={
                "airline": "日本航空",
                "flight_number": "JL872",
                "departure_time": "08:00",
                "arrival_time": "12:30"
            }
        ),
        overview_map=OverviewMap(
            route=["DAY1 上海→东京", "DAY2 东京", "DAY3 东京→河口湖", "DAY4 河口湖→东京", "DAY5 东京→上海"],
            coordinates={
                "day1": {"lat": 31.2304, "lng": 121.4737, "city": "上海"},  # 上海坐标
                "day2": {"lat": 35.6762, "lng": 139.6503, "city": "东京"},
                "day3": {"lat": 35.4981, "lng": 138.7681, "city": "河口湖"},
                "day4": {"lat": 35.6762, "lng": 139.6503, "city": "东京"},
                "day5": {"lat": 31.2304, "lng": 121.4737, "city": "上海"}   # 返回上海
            }
        ),
        category_views=category_views,
        days=days,
        user_preferences=user_preferences,
        tags=["日本", "东京", "河口湖", "富士山", "美食", "文化"],
        notes="这是一次完美的日本之旅，包含了传统文化体验、现代都市探索和自然风光欣赏。"
    )
    
    return trip


if __name__ == "__main__":
    # Test the complete sample data creation
    trip = create_complete_sample_trip()
    print(f"Created complete sample trip: {trip.trip_name}")
    print(f"Trip has {len(trip.days)} days")
    print(f"Total items: {sum(len(day.items) for day in trip.days)}")
    print(f"Transportation items: {len(trip.category_views.transportation.get('international_flights', []) + trip.category_views.transportation.get('domestic_transport', []))}")
    print(f"Accommodation items: {len(trip.category_views.accommodations.get('hotels', []))}")
    print(f"User preferences: {len(trip.user_preferences.preferences)} categories")
