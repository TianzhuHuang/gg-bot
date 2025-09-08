"""
Geocoding service for converting location names to coordinates
"""
import logging
import asyncio
from typing import Dict, Optional, Tuple, List
import json

logger = logging.getLogger(__name__)


class GeocodingService:
    """Service for geocoding location names to coordinates"""
    
    def __init__(self):
        self.google_api_key = None  # Will be set from config
        self.cache = {}  # Simple in-memory cache
        
        # Common location coordinates cache
        self.common_locations = {
            # Tokyo area
            "东京": {"lat": 35.6762, "lng": 139.6503},
            "东京塔": {"lat": 35.6586, "lng": 139.7454},
            "秋叶原": {"lat": 35.6984, "lng": 139.7731},
            "上野公园": {"lat": 35.7167, "lng": 139.7733},
            "浅草寺": {"lat": 35.7148, "lng": 139.7967},
            "新宿": {"lat": 35.6896, "lng": 139.6917},
            "涩谷": {"lat": 35.6580, "lng": 139.7016},
            "台场": {"lat": 35.6300, "lng": 139.7800},
            "明治神宫": {"lat": 35.6762, "lng": 139.6993},
            "银座": {"lat": 35.6719, "lng": 139.7650},
            
            # Disney and specific locations
            "東京迪士尼樂園": {"lat": 35.6329, "lng": 139.8804},
            "東京迪士尼樂園冒險": {"lat": 35.6329, "lng": 139.8804},
            "千葉縣浦安市舞浜1-1": {"lat": 35.6329, "lng": 139.8804},
            "迪士尼樂園": {"lat": 35.6329, "lng": 139.8804},
            
            # Shibuya area
            "澀谷109購物中心": {"lat": 35.6580, "lng": 139.7016},
            "澀谷區道玄坂2-29-1": {"lat": 35.6580, "lng": 139.7016},
            "澀谷十字路口": {"lat": 35.6580, "lng": 139.7016},
            "澀谷區": {"lat": 35.6580, "lng": 139.7016},
            
            # Asakusa area
            "台東區淺草2-3-1": {"lat": 35.7148, "lng": 139.7967},
            "淺草區": {"lat": 35.7148, "lng": 139.7967},
            "淺草": {"lat": 35.7148, "lng": 139.7967},
            
            # Hakone area
            "箱根": {"lat": 35.2324, "lng": 139.1067},
            "箱根神社": {"lat": 35.2324, "lng": 139.1067},
            "箱根温泉": {"lat": 35.2324, "lng": 139.1067},
            
            # Kawaguchi Lake area
            "河口湖": {"lat": 35.4981, "lng": 138.7681},
            "富士山": {"lat": 35.3606, "lng": 138.7274},
            "富士河口湖町": {"lat": 35.4981, "lng": 138.7681},
            
            # Airports
            "东京羽田机场": {"lat": 35.5494, "lng": 139.7798},
            "东京成田机场": {"lat": 35.7720, "lng": 140.3928},
            "上海浦东国际机场": {"lat": 31.1434, "lng": 121.8052},
            
            # Hotels (common ones)
            "东京希尔顿酒店": {"lat": 35.6580, "lng": 139.7016},
            "Relax Hotel Takayama Station": {"lat": 35.4981, "lng": 138.7681},
        }
    
    async def get_coordinates(self, location_name: str) -> Optional[Dict[str, float]]:
        """Get coordinates for a location name"""
        if not location_name:
            return None
            
        # Check cache first
        if location_name in self.cache:
            return self.cache[location_name]
        
        # Check common locations
        if location_name in self.common_locations:
            coords = self.common_locations[location_name]
            self.cache[location_name] = coords
            return coords
        
        # Try to extract coordinates from location name patterns
        coords = self._extract_coordinates_from_name(location_name)
        if coords:
            self.cache[location_name] = coords
            return coords
        
        # If no coordinates found, return None
        logger.warning(f"No coordinates found for location: {location_name}")
        return None
    
    def _extract_coordinates_from_name(self, location_name: str) -> Optional[Dict[str, float]]:
        """Extract coordinates from location name patterns"""
        location_name = location_name.strip()
        
        # Try to match common patterns
        if "东京" in location_name:
            if "塔" in location_name:
                return {"lat": 35.6586, "lng": 139.7454}
            elif "秋叶原" in location_name:
                return {"lat": 35.6984, "lng": 139.7731}
            elif "上野" in location_name:
                return {"lat": 35.7167, "lng": 139.7733}
            elif "浅草" in location_name or "淺草" in location_name:
                return {"lat": 35.7148, "lng": 139.7967}
            elif "新宿" in location_name:
                return {"lat": 35.6896, "lng": 139.6917}
            elif "涩谷" in location_name or "澀谷" in location_name:
                return {"lat": 35.6580, "lng": 139.7016}
            elif "台场" in location_name:
                return {"lat": 35.6300, "lng": 139.7800}
            elif "明治" in location_name:
                return {"lat": 35.6762, "lng": 139.6993}
            elif "银座" in location_name:
                return {"lat": 35.6719, "lng": 139.7650}
            elif "迪士尼" in location_name or "樂園" in location_name:
                return {"lat": 35.6329, "lng": 139.8804}
            else:
                return {"lat": 35.6762, "lng": 139.6503}  # Tokyo center
        
        elif "迪士尼" in location_name or "樂園" in location_name or "舞浜" in location_name:
            return {"lat": 35.6329, "lng": 139.8804}
        elif "澀谷" in location_name or "涩谷" in location_name or "109" in location_name or "十字路口" in location_name:
            return {"lat": 35.6580, "lng": 139.7016}
        elif "淺草" in location_name or "浅草" in location_name or "台東區" in location_name:
            return {"lat": 35.7148, "lng": 139.7967}
        elif "箱根" in location_name:
            return {"lat": 35.2324, "lng": 139.1067}
        elif "河口湖" in location_name or "富士" in location_name:
            return {"lat": 35.4981, "lng": 138.7681}
        elif "机场" in location_name:
            if "羽田" in location_name:
                return {"lat": 35.5494, "lng": 139.7798}
            elif "成田" in location_name:
                return {"lat": 35.7720, "lng": 140.3928}
            elif "浦东" in location_name:
                return {"lat": 31.1434, "lng": 121.8052}
        
        return None
    
    def get_route_coordinates(self, locations: List[str]) -> Dict[str, Dict[str, float]]:
        """Get coordinates for a list of locations for route mapping"""
        route_coords = {}
        
        for i, location in enumerate(locations):
            coords = asyncio.run(self.get_coordinates(location))
            if coords:
                route_coords[f"day_{i+1}"] = {
                    "lat": coords["lat"],
                    "lng": coords["lng"],
                    "city": location
                }
        
        return route_coords
    
    def generate_route_polyline(self, coordinates: List[Dict[str, float]]) -> Optional[str]:
        """Generate a simple polyline for the route (simplified version)"""
        if len(coordinates) < 2:
            return None
        
        # For now, return a simple encoded polyline
        # In production, you would use Google Maps Directions API or similar
        try:
            # Simple polyline encoding (this is a basic implementation)
            # In production, use proper polyline encoding library
            return "simple_route_polyline"  # Placeholder
        except Exception as e:
            logger.error(f"Error generating polyline: {e}")
            return None


# Global instance
geocoding_service = GeocodingService()
