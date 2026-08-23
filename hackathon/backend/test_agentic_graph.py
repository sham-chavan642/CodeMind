"""Adversarial acceptance tests for the adaptive LangGraph orchestration."""

from unittest.mock import patch

from backend.agent import run_research_agent


SEARCH_FAILURE = {"status": "error", "results": [], "error": "simulated provider outage"}
SEARCH_SUCCESS = {
    "status": "ok",
    "results": [
        {"title": "Official evidence", "url": "https://example.com/official", "domain": "example.com", "snippet": "The market grew 18 percent.", "score": 0.9},
        {"title": "Independent evidence", "url": "https://independent.org/report", "domain": "independent.org", "snippet": "The market grew 31 percent.", "score": 0.8},
    ],
}


def test_adversarial_failure_conflict_and_autonomous_replan():
    def search(query, max_results=5):
        if "official source independent evidence" in query:
            return SEARCH_SUCCESS
        return SEARCH_FAILURE

    def scrape(url, max_chars=5000):
        if "independent.org" in url:
            return {"status": "ok", "url": url, "content": "Independent evidence reports 31 percent growth."}
        return {"status": "ok", "url": url, "content": "Official evidence reports 18 percent growth."}

    with patch("backend.agentic_graph.understand_business", return_value={"business_type": "AI service", "search_location": "Pune"}), patch(
        "backend.research_engine.tavily_search", side_effect=search
    ), patch("backend.research_engine.scrape_webpage_content", side_effect=scrape):
        state = run_research_agent("Research the AI service market in Pune", max_iterations=8)

    assert state["task_completed"] is True
    assert state["checkpoint"]["enabled"] is True
    assert state["checkpoint"]["backend"] == "MemorySaver"
    assert state["replans"] == 1
    assert state["recovery_actions"]
    assert state["uncertainty"]["conflicts"] >= 1
    assert state["uncertainty"]["level"] == "medium"
    assert any(step["agent"] == "evidence_verifier" for step in state["research_steps"])
    assert any(event_tool.get("tool") == "tavily_search" and event_tool.get("failed") for event_tool in state["observations"])
