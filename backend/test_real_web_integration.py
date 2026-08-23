"""Opt-in integration test for the real Tavily research pipeline."""

import os

import pytest

from backend.agent import run_research_agent


@pytest.mark.integration
def test_real_tavily_research_returns_current_sources():
    if os.getenv("RUN_REAL_WEB_TESTS", "false").lower() != "true":
        pytest.skip("Set RUN_REAL_WEB_TESTS=true to enable real web tests.")
    if not os.getenv("TAVILY_API_KEY") or os.getenv("TAVILY_API_KEY", "").startswith("your_"):
        pytest.skip("TAVILY_API_KEY is not configured.")

    state = run_research_agent("Research the latest developments in artificial intelligence.", max_iterations=3)

    assert state["task_completed"] is True
    assert state["retrieved_urls"]
    assert state["verified_findings"]
    assert state["final_answer"].strip()
    for source in state["source_records"]:
        assert source["url"].startswith(("http://", "https://"))
        assert source["title"]
        assert source["domain"]
    for finding in state["verified_findings"]:
        assert finding["evidence"]
        assert finding["source_url"] in state["retrieved_urls"]