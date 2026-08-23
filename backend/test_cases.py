"""Behavioral tests for the evidence-first research agent."""

from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.agent import run_research_agent
from backend.main import app
from backend.research_engine import validate_findings, _source_records

SEARCH_RESPONSE = {
    "status": "ok",
    "results": [
        {"title": "Example search result", "url": "https://example.com/research", "domain": "example.com", "snippet": "Evidence returned by the search service.", "published_date": None, "score": 0.9},
        {"title": "Duplicate result", "url": "https://example.com/research", "domain": "example.com", "snippet": "Duplicate evidence.", "published_date": None, "score": 0.8},
    ],
}
SCRAPE_RESPONSE = {"status": "ok", "url": "https://example.com/research", "content": "Detailed evidence extracted from the retrieved page."}


def test_research_pipeline_validates_real_source_shape():
    with patch("backend.research_engine.tavily_search", return_value=SEARCH_RESPONSE) as search, patch("backend.research_engine.scrape_webpage_content", return_value=SCRAPE_RESPONSE) as scrape:
        state = run_research_agent("Research the latest developments in artificial intelligence.", max_iterations=3)
    assert state["task_completed"] is True
    assert search.called
    assert scrape.called
    assert state["verified_findings"]
    assert state["final_answer"].strip()
    assert len(state["source_records"]) == 1
    for source in state["source_records"]:
        assert source["url"].startswith(("http://", "https://"))
        assert source["title"]
        assert source["domain"]
        assert source["content"]
    for finding in state["verified_findings"]:
        assert finding["claim"]
        assert finding["evidence"]
        assert finding["source_url"] in state["retrieved_urls"]


def test_unsupported_finding_is_rejected():
    records = _source_records([SEARCH_RESPONSE["results"][0]])
    findings = [
        {"claim": "unsupported", "evidence": "", "source_title": "", "source_url": "https://not-retrieved.test"},
        {"claim": "supported", "evidence": "evidence", "source_title": "Retrieved", "source_domain": records[0]["domain"], "source_url": records[0]["url"]},
    ]
    valid = validate_findings(findings, [records[0]["url"]])
    assert len(valid) == 1
    assert valid[0]["claim"] == "supported"


def test_research_uses_collaborating_specialist_agents():
    with patch("backend.research_engine.tavily_search", return_value=SEARCH_RESPONSE), patch(
        "backend.research_engine.scrape_webpage_content", return_value=SCRAPE_RESPONSE
    ):
        state = run_research_agent("Research the latest developments in artificial intelligence.", max_iterations=1)

    agents = {step["agent"] for step in state["research_steps"]}
    assert "research_scout" in agents
    assert "evidence_verifier" in agents
    assert any(observation["agent"] == "evidence_verifier" for observation in state["observations"])


def test_api_contract_and_validation():
    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["status"] == "healthy"
        with patch("backend.research_engine.tavily_search", return_value=SEARCH_RESPONSE), patch("backend.research_engine.scrape_webpage_content", return_value=SCRAPE_RESPONSE):
            response = client.post("/api/research/run", json={"goal": "Research current technology developments.", "max_iterations": 1})
        assert response.status_code == 200
        payload = response.json()
        for field in ("final_answer", "research_steps", "observations", "verified_findings", "retrieved_urls", "search_queries"):
            assert field in payload
        assert payload["verified_findings"]
        assert client.post("/api/research/run", json={"goal": ""}).status_code == 400
        assert client.post("/api/research/run", json={"goal": "valid", "max_iterations": 0}).status_code == 400
        assert client.post("/api/research/run", json={}).status_code == 422
