import os
import json
import logging
import requests
import xml.etree.ElementTree as ET
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

def search_research_papers(query_or_topic: str, max_results: int = 3) -> List[Dict[str, Any]]:
    """
    Queries ArXiv API for scientific research papers, novel architectures,
    and technical publications related to the competitor or target technology.
    """
    papers: List[Dict[str, Any]] = []

    # Query the live ArXiv API.
    try:
        url = f"http://export.arxiv.org/api/query?search_query=all:{requests.utils.quote(query_or_topic)}&start=0&max_results={max_results}"
        resp = requests.get(url, timeout=5)
        if resp.status_code == 200:
            root = ET.fromstring(resp.content)
            # Namespace for Atom feed
            ns = {'atom': 'http://www.w3.org/2005/Atom'}
            for entry in root.findall('atom:entry', ns):
                title = entry.find('atom:title', ns)
                summary = entry.find('atom:summary', ns)
                published = entry.find('atom:published', ns)
                link = entry.find('atom:id', ns)
                authors = [a.find('atom:name', ns).text for a in entry.findall('atom:author', ns) if a.find('atom:name', ns) is not None]

                papers.append({
                    "arxiv_id": link.text.split('/')[-1] if link is not None and link.text else "",
                    "title": title.text.strip().replace('\n', ' ') if title is not None and title.text else "ArXiv Paper",
                    "authors": authors[:3],
                    "published": published.text[:10] if published is not None and published.text else "2026",
                    "summary": (summary.text.strip().replace('\n', ' ')[:250] + "...") if summary is not None and summary.text else "No summary available.",
                    "impact_area": "",
                    "pdf_url": link.text if link is not None else ""
                })
        if papers:
            return papers[:max_results]
    except Exception as e:
        logger.warning("ArXiv query failed: %s", e)
    return papers[:max_results]
