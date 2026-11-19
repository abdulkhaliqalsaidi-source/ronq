"""
delivery.selectors

Geo-spatial and branch inventory selectors.
Implements Haversine distance calculations in pure Python without requiring PostGIS extensions.
"""
from __future__ import annotations
import math
from typing import Any, Optional
from core.models import StoreBranch
from .models import BranchInventory


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculates great-circle distance between two GPS coordinates in kilometers."""
    radius_earth_km = 6371.0

    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return round(radius_earth_km * c, 2)


def get_nearest_branches_with_stock(
    *,
    user_lat: float,
    user_lng: float,
    product_id: Optional[int] = None,
    max_results: int = 10,
) -> list[dict[str, Any]]:
    """
    Finds store branches ordered by proximity to the user's GPS coordinates,
    annotating real-time stock availability for the given product.
    """
    branches = StoreBranch.objects.filter(is_active=True)
    results = []

    stock_map = {}
    if product_id:
        stock_map = dict(
            BranchInventory.objects.filter(product_id=product_id)
            .values_list("branch_id", "quantity")
        )

    for branch in branches:
        distance = None
        if branch.latitude is not None and branch.longitude is not None:
            distance = haversine_distance(
                user_lat, user_lng, float(branch.latitude), float(branch.longitude)
            )

        available_stock = stock_map.get(branch.id, 0) if product_id else None

        results.append({
            "id": branch.id,
            "name": branch.name,
            "city": branch.city,
            "address": branch.address,
            "phone": branch.phone,
            "opening_hours": branch.opening_hours,
            "latitude": float(branch.latitude) if branch.latitude else None,
            "longitude": float(branch.longitude) if branch.longitude else None,
            "distance_km": distance,
            "is_in_stock": (available_stock > 0) if product_id else True,
            "available_stock": available_stock,
        })

    # Sort branches with known distance first, then by distance ascending
    results.sort(key=lambda x: (x["distance_km"] is None, x["distance_km"] or 0))
    return results[:max_results]
