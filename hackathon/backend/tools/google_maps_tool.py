"""Google Maps / Places integration for local competitor intelligence."""

import logging
import math
import os
import re
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote_plus

import requests

logger = logging.getLogger(__name__)

PLACES_TEXT_SEARCH = "https://maps.googleapis.com/maps/api/place/textsearch/json"
GEOCODE_URL = "https://maps.googleapis.com/maps/api/geocode/json"


def _api_key() -> Optional[str]:
    key = os.getenv("GOOGLE_MAPS_API_KEY", "").strip()
    if not key or key.startswith(("your_", "mock_")):
        return None
    return key


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))


def _miles(km: float) -> float:
    return round(km * 0.621371, 1)


def geocode_location(location: str) -> Optional[Tuple[float, float]]:
    """Return (lat, lng) for a place name."""
    key = _api_key()
    if not key or not location.strip():
        return None
    try:
        response = requests.get(
            GEOCODE_URL,
            params={"address": location.strip(), "key": key},
            timeout=12,
        )
        response.raise_for_status()
        results = response.json().get("results", [])
        if not results:
            return None
        loc = results[0]["geometry"]["location"]
        return float(loc["lat"]), float(loc["lng"])
    except (requests.RequestException, KeyError, TypeError, ValueError) as exc:
        logger.warning("Geocoding failed for %s: %s", location, exc)
        return None


def extract_location_from_text(text: str) -> Optional[str]:
    """Heuristic extraction of city/location from business idea text."""
    patterns = [
        r"\bin\s+([A-Z][a-zA-Z\s,.-]{2,40}?)(?:\s+with|\s+and|\s+for|\?|\.|$)",
        r"\bat\s+([A-Z][a-zA-Z\s,.-]{2,40}?)(?:\s+with|\s+and|\?|\.|$)",
        r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\s*,\s*India\b",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            loc = match.group(1).strip(" .,;")
            if len(loc) >= 3:
                return loc
    return None


def search_nearby_competitors(
    business_query: str,
    location: Optional[str] = None,
    max_results: int = 8,
) -> Dict[str, Any]:
    """
    Search Google Places for nearby competitors.
    Returns structured competitor list or explicit unavailability message.
    """
    key = _api_key()
    if not key:
        return {
            "status": "unavailable",
            "error": "GOOGLE_MAPS_API_KEY is not configured.",
            "competitors": [],
        }

    loc = location or extract_location_from_text(business_query)
    search_text = business_query.strip()
    if loc and loc.lower() not in search_text.lower():
        search_text = f"{business_query} in {loc}"

    origin = geocode_location(loc) if loc else None

    try:
        response = requests.get(
            PLACES_TEXT_SEARCH,
            params={"query": search_text, "key": key},
            timeout=15,
        )
        response.raise_for_status()
        payload = response.json()
        status = payload.get("status", "UNKNOWN")
        if status not in ("OK", "ZERO_RESULTS"):
            return {
                "status": "error",
                "error": f"Google Places API returned: {status}",
                "competitors": [],
            }
        raw_results = payload.get("results", [])[:max_results]
    except requests.RequestException as exc:
        logger.warning("Google Places search failed: %s", exc)
        return {"status": "error", "error": str(exc), "competitors": []}

    competitors: List[Dict[str, Any]] = []
    for place in raw_results:
        name = place.get("name", "").strip()
        if not name:
            continue
        lat = place.get("geometry", {}).get("location", {}).get("lat")
        lng = place.get("geometry", {}).get("location", {}).get("lng")
        distance_mi = None
        if origin and lat is not None and lng is not None:
            distance_mi = _miles(_haversine_km(origin[0], origin[1], float(lat), float(lng)))

        types = place.get("types") or []
        business_type = ", ".join(t.replace("_", " ").title() for t in types[:2]) or "Local Business"
        rating = place.get("rating")
        competitors.append({
            "name": name,
            "business_type": business_type,
            "rating": rating,
            "distance_mi": distance_mi,
            "address": place.get("formatted_address", ""),
            "place_id": place.get("place_id"),
            "market_share": None,
        })

    if not competitors:
        return {
            "status": "empty",
            "error": "No local competitors found for this query.",
            "competitors": [],
            "location": loc,
        }

    total_ratings = sum(c.get("rating") or 0 for c in competitors) or 1
    for comp in competitors:
        share = round(((comp.get("rating") or 3.5) / total_ratings) * 100)
        comp["market_share"] = min(share, 45)

    return {
        "status": "ok",
        "competitors": competitors,
        "location": loc,
        "origin": {"lat": origin[0], "lng": origin[1]} if origin else None,
    }
