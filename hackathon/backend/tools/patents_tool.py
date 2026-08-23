import os
import json
import logging
import requests
from typing import List, Dict, Any, Optional
from datetime import datetime
from .web_search import tavily_search

logger = logging.getLogger(__name__)

def search_patents(query_or_company: str, max_results: int = 4) -> List[Dict[str, Any]]:
    """
    Searches patent registries (e.g. USPTO, Google Patents, WIPO) for patent applications,
    granted claims, filing trends, and intellectual property moats.
    """
    result = tavily_search(f"{query_or_company} patents USPTO patent filings", max_results=max_results)
    if result.get("status") != "ok":
        return []
    return result.get("results", [])
