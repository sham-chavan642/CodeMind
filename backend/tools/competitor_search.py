import json
import logging
from typing import Dict, Any, List, Optional
from .web_search import tavily_search

logger = logging.getLogger(__name__)


def competitor_profile_search(company_name: str) -> Dict[str, Any]:
    """
    Collects structured competitor intelligence including:
    - Company Overview
    - Products & Core Services
    - Recent Strategic Announcements
    - Target Market & Positioning
    - Pricing Model
    - Key Strengths and Competitive Threats
    """
    clean_name = company_name.strip()
    result = tavily_search(f"{clean_name} company overview products latest developments", max_results=5)
    if result.get("status") != "ok":
        return result
    return {"status": "ok", "company_name": clean_name, "sources": result["results"]}


def compare_competitors(competitor_a: str, competitor_b: str) -> Dict[str, Any]:
    """
    Directly compares two competitors across core product dimensions, feature offerings,
    market positioning, and latest strategic moves.
    """
    profile_a = competitor_profile_search(competitor_a)
    profile_b = competitor_profile_search(competitor_b)

    if profile_a.get("status") != "ok" or profile_b.get("status") != "ok":
        return {"status": "error", "error": "One or both comparison searches failed.", "competitor_a": profile_a, "competitor_b": profile_b}
    return {"status": "ok", "competitor_a": profile_a, "competitor_b": profile_b}
