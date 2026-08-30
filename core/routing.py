"""
Routing abstraction layer (Step 33).
Defines a provider-agnostic interface for distance and travel-time calculations,
allowing local Euclidean calculation (default) or external providers (e.g. OSRM, OSM).
"""

import math
from abc import ABC, abstractmethod
from typing import Tuple, Optional


class RoutingProvider(ABC):
    """Abstract base class for routing providers."""

    @abstractmethod
    def calculate_distance_km(
        self, origin: Tuple[float, float], destination: Tuple[float, float]
    ) -> float:
        """Returns distance in kilometers between origin and destination coordinates."""
        pass


class EuclideanRoutingProvider(RoutingProvider):
    """Default local provider using Euclidean distance approximation (1 degree approx 111 km)."""

    def calculate_distance_km(
        self, origin: Tuple[float, float], destination: Tuple[float, float]
    ) -> float:
        return round(
            math.sqrt((origin[0] - destination[0]) ** 2 + (origin[1] - destination[1]) ** 2) * 111.0,
            2,
        )


# Default provider instance
DEFAULT_ROUTING_PROVIDER: RoutingProvider = EuclideanRoutingProvider()


def get_distance_km(
    origin: Tuple[float, float],
    destination: Tuple[float, float],
    provider: Optional[RoutingProvider] = None,
) -> float:
    """Helper function to calculate distance using the specified or default provider."""
    active_provider = provider or DEFAULT_ROUTING_PROVIDER
    return active_provider.calculate_distance_km(origin, destination)
