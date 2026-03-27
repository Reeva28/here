"""
OneMap Integration Module
Searches OneMap API for place verification
"""

import requests
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)

# OneMap API Configuration
ACCESS_TOKEN = "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyX2lkIjoxMjI1MSwiZm9yZXZlciI6ZmFsc2UsImlzcyI6Ik9uZU1hcCIsImlhdCI6MTc3NDUzODQzNiwibmJmIjoxNzc0NTM4NDM2LCJleHAiOjE3NzQ3OTc2MzYsImp0aSI6ImU4NThlODIwLTZhY2UtNGJlZC1hMDYyLTFmZGE2ZWJhMjNhNyJ9.KtAsH_TsqCoBLsNFL9A-Z6SbbA9SYRN8Ssrh2YxS_KfHceqZj8fLZo4mdIeKWGRJWXbmf_YFK8oWdPTrUv_3fpDnZ827KvOoZ-rSusrmFLJLM4xGHo4DvVXQf6FztCyqxwZE6rXNHwlSe70EM1prOJvQsDthumfEKkKr9YBTwdmp9MRbrfLew78Bh3aFxJjz1JYi2f15XvP_SBUA1qaS-bXwTClETp0hRu6u32IgH2yoFNU5eNcTu0HnQ25tLbBjIpvrFRXvZgGISJ4_wskVDMZKWpSwjWUqdSAot7VLb2FmRd9il_0Mg6PMWi6DfBBcm2dGO8bWJNTJdRqrRmCD-g"
HEADERS = {"Authorization": ACCESS_TOKEN}

CATEGORY_MAP = {
    ("amenity", "restaurant"): "restaurant",
    ("amenity", "cafe"): "cafe",
    ("amenity", "fast_food"): "restaurant",
    ("amenity", "food_court"): "restaurant",
    ("tourism", "hotel"): "hotel",
    ("tourism", "hostel"): "hotel",
    ("tourism", "guest_house"): "hotel",
    ("tourism", "motel"): "hotel",
    ("tourism", "attraction"): "tourist_attraction",
    ("tourism", "museum"): "tourist_attraction",
    ("tourism", "gallery"): "tourist_attraction",
    ("tourism", "viewpoint"): "tourist_attraction",
    ("tourism", "zoo"): "tourist_attraction",
    ("historic", "monument"): "tourist_attraction",
    ("tourism", "theme_park"): "amusement_park",
    ("leisure", "amusement_arcade"): "amusement_park",
    ("shop", "mall"): "shopping_mall",
    ("shop", "department_store"): "department_store",
    ("amenity", "marketplace"): "shopping_mall",
    ("shop", "supermarket"): "grocery_store",
    ("shop", "convenience"): "grocery_store",
    ("shop", "grocery"): "grocery_store",
    ("amenity", "pharmacy"): "pharmacy",
    ("shop", "chemist"): "pharmacy",
    ("amenity", "fuel"): "fuel_station",
}

THEME_MAPPING = {
    "grocery_store": "supermarkets",
    "hotel": "hotels",
    "restaurant": "hawkercentre",
    "cafe": "hawkercentre",
    "tourist_attraction": "museum",
    "pharmacy": "pharmacy",
}


def search_onemap(query: str) -> Optional[Dict[str, Any]]:
    """
    Search OneMap for a specific building/place name
    
    Args:
        query: Place name to search for
        
    Returns:
        JSON response from OneMap API or None if error
    """
    url = f"https://www.onemap.gov.sg/api/common/elastic/search?searchVal={query}&returnGeom=Y&getAddrDetails=Y&pageNum=1"
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        if response.status_code == 200:
            return response.json()
        logger.warning(f"OneMap API returned status {response.status_code} for query: {query}")
    except requests.exceptions.Timeout:
        logger.error(f"OneMap API timeout for query: {query}")
    except Exception as e:
        logger.error(f"Error searching OneMap for {query}: {e}")
    return None


def get_onemap_theme(theme_name: str) -> list:
    """
    Download all points for a specific category from OneMap
    
    Args:
        theme_name: Theme name to fetch (e.g., 'supermarkets', 'hotels')
        
    Returns:
        List of theme objects or empty list if error
    """
    url = f"https://www.onemap.gov.sg/api/public/themes/getThemeInfo?queryName={theme_name}"
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if 'Theme_Object' in data:
                return data['Theme_Object']
    except Exception as e:
        logger.error(f"Error fetching OneMap theme {theme_name}: {e}")
    return []
