import os
import json
import logging
from io import BytesIO
from pathlib import Path
from typing import List, Dict, Any, Optional
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from pypdf import PdfReader
from urllib.parse import urlparse

logger = logging.getLogger(__name__)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")
logger.info("TAVILY_API_KEY configured: %s", bool(os.getenv("TAVILY_API_KEY")))

TAVILY_SEARCH_URL = "https://api.tavily.com/search"

TOOL_DEFINITIONS = {
    "tavily_search": {
        "name": "Tavily Web Search",
        "description": "Search the live web for current, news, market, competitor, and evidence-based research information.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "The web research query."},
                "max_results": {"type": "integer", "minimum": 1, "maximum": 10}
            },
            "required": ["query"]
        },
        "output_format": "{status: 'ok'|'error', results: [{title, snippet, url}], error: optional string}"
    },
    "scrape_webpage_content": {
        "name": "Webpage Content Scraper",
        "description": "Fetch and extract readable text from a specific webpage URL for detailed evidence.",
        "input_schema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "An absolute HTTP or HTTPS webpage URL."},
                "max_chars": {"type": "integer", "minimum": 500, "maximum": 10000}
            },
            "required": ["url"]
        },
        "output_format": "{status: 'ok'|'error', url, content, error: optional string}"
    }
}


def tavily_search(query: str, max_results: int = 5) -> Dict[str, Any]:
    """Search Tavily and return normalized results without fabricating offline data."""
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key or api_key.startswith("your_"):
        message = "TAVILY_API_KEY is missing. Add it to .env to enable live web search."
        logger.error(message)
        return {"status": "error", "results": [], "error": message}
    if not query or not query.strip():
        return {"status": "error", "results": [], "error": "Search query cannot be empty."}

    try:
        response = requests.post(
            TAVILY_SEARCH_URL,
            json={
                "api_key": api_key,
                "query": query.strip(),
                "search_depth": "advanced",
                "max_results": max(1, min(max_results, 10)),
                "include_answer": False,
                "include_raw_content": False,
            },
            timeout=float(os.getenv("TAVILY_TIMEOUT_SECONDS", "15")),
        )
        response.raise_for_status()
        payload = response.json()
        results = [
            {
                "title": item.get("title", "Untitled"),
                "snippet": item.get("content", ""),
                "url": item.get("url", ""),
                "domain": urlparse(item.get("url", "")).netloc.lower().removeprefix("www."),
                "published_date": item.get("published_date"),
                "score": item.get("score"),
            }
            for item in payload.get("results", [])
            if item.get("url")
        ]
        if not results:
            return {"status": "empty", "results": [], "error": "Tavily returned no results."}
        logger.info("[TOOL] Tavily search completed with %d results", len(results))
        return {"status": "ok", "results": results}
    except requests.Timeout:
        message = "Tavily search timed out. Try again or increase TAVILY_TIMEOUT_SECONDS."
        logger.error(message)
        return {"status": "error", "results": [], "error": message}
    except requests.RequestException as exc:
        message = f"Tavily search failed: {exc}"
        logger.error(message)
        return {"status": "error", "results": [], "error": message}
    except (TypeError, ValueError) as exc:
        message = f"Tavily returned an invalid response: {exc}"
        logger.error(message)
        return {"status": "error", "results": [], "error": message}


def scrape_webpage_content(url: str, max_chars: int = 1500) -> Dict[str, Any]:
    """Fetch and extract webpage text, returning explicit errors for bad URLs/failures."""
    if not isinstance(url, str) or not url.lower().startswith(("http://", "https://")):
        return {"status": "error", "url": url, "content": "", "error": "URL must start with http:// or https://."}
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36",
            "Accept": "application/pdf,text/html,application/xhtml+xml,*/*;q=0.8",
            "Referer": "https://www.bseindia.com/",
        }
        resp = requests.get(url, headers=headers, timeout=float(os.getenv("SCRAPER_TIMEOUT_SECONDS", "10")))
        resp.raise_for_status()
        if "application/pdf" in resp.headers.get("content-type", "").lower() or url.lower().endswith(".pdf"):
            reader = PdfReader(BytesIO(resp.content))
            text = " ".join(page.extract_text() or "" for page in reader.pages).strip()
            if not text:
                return {"status": "error", "url": url, "content": "", "error": "PDF contained no readable text."}
            return {"status": "ok", "url": url, "content": text[:max_chars]}
        soup = BeautifulSoup(resp.text, "html.parser")
        for element in soup(["script", "style", "nav", "footer"]):
            element.extract()
        text = soup.get_text(separator=" ", strip=True)
        if not text:
            return {"status": "error", "url": url, "content": "", "error": "Page contained no readable text."}
        return {"status": "ok", "url": url, "content": text[:max_chars]}
    except requests.Timeout:
        return {"status": "error", "url": url, "content": "", "error": "Webpage scraping timed out."}
    except requests.RequestException as exc:
        return {"status": "error", "url": url, "content": "", "error": f"Webpage scraping failed: {exc}"}
    except Exception as exc:
        logger.warning("Webpage scraping failed for %s: %s", url, exc)
        return {"status": "error", "url": url, "content": "", "error": f"Webpage scraping failed: {exc}"}
