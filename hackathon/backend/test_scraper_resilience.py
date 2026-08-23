from unittest.mock import patch

from backend.research_engine import run_generic_research


SEARCH_RESULTS = [
    {"title": f"Source {index}", "snippet": f"Search fact {index}.", "url": f"https://example.com/{index}", "score": 1.0 - index / 10}
    for index in range(1, 6)
]


def scrape_result(url):
    return {"status": "ok", "url": url, "content": f"Verified evidence from {url}."}


def test_one_failed_source_does_not_stop_research():
    def scrape(url, max_chars=5000):
        if url.endswith("/3"):
            raise ValueError("SSL certificate verification failed")
        return scrape_result(url)

    with patch("backend.research_engine.tavily_search", return_value={"status": "ok", "results": SEARCH_RESULTS}), patch(
        "backend.research_engine.scrape_webpage_content", side_effect=scrape
    ):
        state = run_generic_research("AI trends 2026", max_iterations=1)

    assert len(state["verified_findings"]) == 4
    assert len(state["source_records"]) == 4
    assert state["prioritized_insights"]
    assert state["final_answer"].count("Source") >= 4
    assert "certificate" not in state["final_answer"].lower()


def test_returned_scraper_errors_are_skipped():
    def scrape(url, max_chars=5000):
        if url.endswith("/2"):
            return {"status": "error", "url": url, "content": "", "error": "HTTP 403"}
        if url.endswith("/4"):
            return {"status": "error", "url": url, "content": "", "error": "timeout"}
        return scrape_result(url)

    with patch("backend.research_engine.tavily_search", return_value={"status": "ok", "results": SEARCH_RESULTS}), patch(
        "backend.research_engine.scrape_webpage_content", side_effect=scrape
    ):
        state = run_generic_research("job in india", max_iterations=1)

    assert len(state["verified_findings"]) == 3
    assert {source["url"] for source in state["source_records"]} == {
        "https://example.com/1", "https://example.com/3", "https://example.com/5"
    }
    assert "HTTP 403" not in state["final_answer"]
    assert state["final_answer"].count("Some sources could not be processed") == 1


def test_all_scrapes_failing_returns_graceful_fallback():
    with patch("backend.research_engine.tavily_search", return_value={"status": "ok", "results": SEARCH_RESULTS}), patch(
        "backend.research_engine.scrape_webpage_content",
        side_effect=TimeoutError("request timed out"),
    ):
        state = run_generic_research("Tesla vs BYD", max_iterations=1)

    assert state["verified_findings"] == []
    assert state["source_records"] == []
    assert "could not verify enough relevant information" in state["final_answer"]
    assert "timed out" not in state["final_answer"]
