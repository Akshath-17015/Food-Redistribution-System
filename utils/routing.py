import requests
import math
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RoutingAPI:
    def __init__(self):
        # OSRM public API (longitude, latitude)
        self.base_url = "http://router.project-osrm.org/route/v1/driving"
        self._cache = {}
        self._consecutive_failures = 0
        self._max_failures = 3

    def get_driving_distance(self, loc1, loc2):
        """
        Get driving distance between two (lat, lon) coordinates in kilometers.
        Uses OSRM API with in-memory caching to prevent rate limits.
        Falls back quickly to Euclidean distance if OSRM is unreachable.
        """
        if not loc1 or not loc2 or None in loc1 or None in loc2:
            return 999.0

        lat1, lon1 = loc1
        lat2, lon2 = loc2

        # Fast Euclidean estimation helper
        def euclidean_estimate():
            return round(math.sqrt((lat1 - lat2)**2 + (lon1 - lon2)**2) * 111.0, 2)

        # Sort locations to ensure (A, B) and (B, A) hit the same cache key
        cache_key = tuple(sorted((loc1, loc2)))
        
        if cache_key in self._cache:
            return self._cache[cache_key]

        # Circuit breaker: if OSRM failed multiple times, use fast Euclidean fallback
        if self._consecutive_failures >= self._max_failures:
            dist = euclidean_estimate()
            self._cache[cache_key] = dist
            return dist

        # API format: {lon},{lat};{lon},{lat}
        url = f"{self.base_url}/{lon1},{lat1};{lon2},{lat2}?overview=false"

        try:
            response = requests.get(url, timeout=1.5)
            response.raise_for_status()
            data = response.json()
            
            if data.get("code") == "Ok" and data.get("routes"):
                distance_km = round(data["routes"][0]["distance"] / 1000.0, 2)
                self._cache[cache_key] = distance_km
                self._consecutive_failures = 0
                return distance_km
            
            logger.warning(f"No route found between {loc1} and {loc2}. Using fallback.")
            self._consecutive_failures += 1
            
        except Exception as e:
            logger.warning(f"OSRM API error ({e}). Using Euclidean fallback.")
            self._consecutive_failures += 1

        dist = euclidean_estimate()
        self._cache[cache_key] = dist
        return dist

# Singleton instance
routing_engine = RoutingAPI()

