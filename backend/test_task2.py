"""Deterministic Task 2 checks for dynamic external-tool selection."""

import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.agent import run_research_agent
from backend.research_engine import generate_search_queries, classify_question
from backend.tools.web_search import TOOL_DEFINITIONS, tavily_search, scrape_webpage_content


class Task2ToolCallingTests(unittest.TestCase):
    def setUp(self):
        self.search_result = {
            "status": "ok",
            "results": [{
                "title": "Tata Motors newsroom",
                "snippet": "A current company update.",
                "url": "https://example.com/tata-update",
                "score": 0.9,
            }],
        }
        self.scrape_result = {
            "status": "ok",
            "url": "https://example.com/tata-update",
            "content": "Detailed source evidence.",
        }

    def test_current_query_uses_tavily_then_scraper(self):
        with patch("backend.research_engine.tavily_search", return_value=self.search_result) as search, patch(
            "backend.research_engine.scrape_webpage_content", return_value=self.scrape_result
        ) as scraper:
            state = run_research_agent("Research Tata Motors latest developments in 2026.", max_iterations=2)

        self.assertTrue(state["task_completed"])
        self.assertGreaterEqual(search.call_count, 1)
        scraper.assert_called_once_with("https://example.com/tata-update", max_chars=5000)
        self.assertIn("Detailed source evidence", state["final_answer"])

    def test_general_factual_question_uses_live_search(self):
        with patch("backend.research_engine.tavily_search", return_value={"status": "error", "results": [], "error": "missing key"}) as search, patch("backend.research_engine.scrape_webpage_content") as scraper:
            state = run_research_agent("What is artificial intelligence?", max_iterations=2)

        search.assert_called_once()
        scraper.assert_not_called()
        self.assertIn("Web research could not be completed", state["final_answer"])

    def test_url_query_uses_only_scraper(self):
        with patch("backend.research_engine.tavily_search") as search, patch(
            "backend.research_engine.scrape_webpage_content", return_value=self.scrape_result
        ) as scraper:
            state = run_research_agent("Summarize https://example.com/tata-update", max_iterations=1)

        search.assert_not_called()
        scraper.assert_called_once()
        self.assertEqual(state["observations"][0]["tool"], "scrape_webpage_content")

    def test_tool_contracts_and_errors_are_explicit(self):
        self.assertIn("tavily_search", TOOL_DEFINITIONS)
        self.assertIn("scrape_webpage_content", TOOL_DEFINITIONS)
        with patch.dict(os.environ, {"TAVILY_API_KEY": ""}):
            result = tavily_search("current news")
        self.assertEqual(result["status"], "error")
        self.assertIn("TAVILY_API_KEY", result["error"])
        self.assertEqual(scrape_webpage_content("not-a-url")["status"], "error")

    def test_search_strategy_adapts_to_different_domains(self):
        questions = [
            "What are the latest AI developments in 2026?",
            "Compare React and Angular for web development.",
            "What are the most in-demand AI/ML skills in India in 2026?",
            "Research Tata Motors latest developments.",
            "What are the latest major technology news stories?",
        ]
        plans = [generate_search_queries(question, classify_question(question)) for question in questions]
        self.assertEqual(len({tuple(plan) for plan in plans}), len(questions))
        self.assertEqual(classify_question(questions[1])["type"], "comparison")

    def test_api_contract_for_valid_and_invalid_requests(self):
        from backend.main import app

        with patch("backend.research_engine.tavily_search", return_value=self.search_result), patch(
            "backend.research_engine.scrape_webpage_content", return_value=self.scrape_result
        ):
            with TestClient(app) as client:
                response = client.post("/api/research/run", json={"goal": "Research current AI developments."})
                empty_response = client.post("/api/research/run", json={"goal": "   "})
                invalid_response = client.post("/api/research/run", json={"goal": "AI", "max_iterations": 0})

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["final_answer"])
        self.assertIn("verified_findings", payload)
        self.assertIn("retrieved_urls", payload)
        self.assertEqual(empty_response.status_code, 400)
        self.assertEqual(invalid_response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
