"""Generic evidence-first web research workflow.

This module deliberately treats search output as data, not as a prompt for
invented facts. Every report claim is an excerpt tied to a retrieved URL.
"""

import logging
import re
from datetime import datetime, timezone
from typing import Any, Dict, Generator, List, Optional
from urllib.parse import urlparse

from .tools.web_search import scrape_webpage_content, tavily_search

logger = logging.getLogger(__name__)

CURRENT_TERMS = re.compile(
    r"\b(latest|today|current|now|recent|recently|this week|this month|202[0-9]|"
    r"news|developments?|price|ranking|in-demand|market|won|release)\b",
    re.IGNORECASE,
)
COMPARISON_TERMS = re.compile(r"\b(compare|comparison|versus|vs\.?|difference|better|best)\b", re.IGNORECASE)


def classify_question(question: str) -> Dict[str, Any]:
    """Classify intent without limiting the supported research domain."""
    lower = question.lower()
    if COMPARISON_TERMS.search(question):
        question_type = "comparison"
    elif re.search(r"\b(news|happened|stories|headlines)\b", lower):
        question_type = "news"
    elif re.search(r"\b(price|cost|gold|stock|financial|economic|jobs|salary)\b", lower):
        question_type = "time_sensitive_factual"
    elif re.search(r"\b(company|business|startup|organization|university|restaurant|product)\b", lower):
        question_type = "entity_or_product_research"
    elif re.search(r"\b(research|study|papers?|academic|scientific|climate|technology|skills?)\b", lower):
        question_type = "topic_research"
    else:
        question_type = "general_factual_research"
    return {
        "type": question_type,
        "requires_current_web": bool(CURRENT_TERMS.search(question)),
        "requires_comparison": bool(COMPARISON_TERMS.search(question)),
        "as_of": datetime.now(timezone.utc).date().isoformat(),
    }


def _comparison_subjects(question: str) -> List[str]:
    match = re.search(r"(?:compare|comparison of)\s+(.+?)\s+(?:and|with|vs\.?|versus)\s+(.+?)(?:\s+for|\s+in|\?|$)", question, re.IGNORECASE)
    if not match:
        return []
    return [match.group(1).strip(" .?!"), match.group(2).strip(" .?!")]


def generate_search_queries(question: str, intent: Dict[str, Any]) -> List[str]:
    """Generate a variable-depth search plan from the question's meaning."""
    queries = [question.strip()]
    subjects = _comparison_subjects(question)
    if subjects:
        queries.extend([f"{subject} {question}" for subject in subjects])
        queries.append(f"{subjects[0]} {subjects[1]} independent comparison evidence")
    elif intent["type"] == "news":
        queries.extend([f"{question} official statement", f"{question} reputable news analysis"])
    elif intent["type"] == "time_sensitive_factual":
        queries.append(f"{question} official data source")
    elif intent["type"] in ("entity_or_product_research", "topic_research"):
        queries.extend([f"{question} official source", f"{question} independent analysis"])
    if intent["requires_current_web"]:
        queries = [f"{query} {intent['as_of'][:4]}" if intent["as_of"][:4] not in query else query for query in queries]
    return list(dict.fromkeys(queries))


def _domain(url: str) -> str:
    return urlparse(url).netloc.lower().removeprefix("www.")


def _source_records(search_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    records = []
    seen = set()
    for item in search_results:
        url = item.get("url", "")
        if not isinstance(url, str) or not url.startswith(("http://", "https://")) or url in seen:
            continue
        seen.add(url)
        title = (item.get("title") or "").strip()
        domain = item.get("domain") or _domain(url)
        if not title or not domain:
            continue
        records.append({
            "title": title,
            "url": url,
            "domain": domain,
            "snippet": item.get("snippet", ""),
            "published_date": item.get("published_date"),
            "score": item.get("score"),
            "content": item.get("snippet", ""),
            "scraped": False,
        })
    return records


def _select_sources(records: List[Dict[str, Any]], intent: Dict[str, Any]) -> List[Dict[str, Any]]:
    limit = 3 if intent["requires_comparison"] or intent["requires_current_web"] else 2
    trusted_suffixes = (".gov", ".gov.in", ".edu", ".ac.in", ".org")

    def ranking_score(record: Dict[str, Any]) -> float:
        relevance = record.get("score") or 0
        domain = record.get("domain", "")
        quality_bonus = 0.15 if domain.endswith(trusted_suffixes) else 0
        return relevance + quality_bonus

    return sorted(records, key=ranking_score, reverse=True)[:limit]


def verify_sources(records: List[Dict[str, Any]], question: str, intent: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Create findings only from evidence present in retrieved sources."""
    findings = []
    for record in records:
        evidence = (record.get("content") or record.get("snippet") or "").strip()
        if not evidence or not record.get("url"):
            continue
        findings.append({
            "claim": evidence[:500],
            "evidence": evidence[:1200],
            "source_title": record["title"],
            "source_url": record["url"],
            "source_domain": record["domain"],
            "published_date": record.get("published_date"),
            "confidence": "high" if record.get("scraped") else "medium",
        })
    return findings


def validate_findings(findings: List[Dict[str, Any]], retrieved_urls: List[str]) -> List[Dict[str, Any]]:
    """Reject findings without evidence, valid URLs, or source provenance."""
    valid = []
    allowed = set(retrieved_urls)
    for finding in findings:
        url = finding.get("source_url", "")
        if (
            finding.get("evidence")
            and url in allowed
            and url.startswith(("http://", "https://"))
            and finding.get("source_title")
            and finding.get("source_domain")
        ):
            valid.append(finding)
    return valid


def render_report(question: str, intent: Dict[str, Any], findings: List[Dict[str, Any]],
                  search_error: Optional[str] = None, source_count: int = 0) -> str:
    if search_error:
        return (
            f"# Research Unavailable\n\n## {question}\n\n"
            f"Web research could not be completed because the search service is currently unavailable. "
            f"{search_error}"
        )
    if not findings:
        return f"# Research Result\n\n## {question}\n\nInsufficient verified information was found."

    section_names = {
        "comparison": "Comparison Evidence",
        "news": "News Evidence",
        "time_sensitive_factual": "Current Evidence",
        "entity_or_product_research": "Entity and Product Evidence",
        "topic_research": "Topic Evidence",
    }
    evidence_heading = section_names.get(intent["type"], "Key Evidence")
    summary = findings[0]["claim"][:300]
    lines = [
        f"# Research Result\n\n## {question}",
        f"\n**Research type:** {intent['type']}  \n**Research date (UTC):** {intent['as_of']}  \n**Sources used:** {source_count}",
        f"\n## Executive Summary\n{summary}",
        "\n## Key Findings",
        "\n".join(f"- {finding['claim'][:300]}" for finding in findings),
        f"\n## {evidence_heading}",
    ]
    for index, finding in enumerate(findings, 1):
        date = f"; published {finding['published_date']}" if finding.get("published_date") else ""
        lines.append(
            f"\n### {index}. {finding['source_title']}\n"
            f"**Claim supported by source:** {finding['claim']}\n\n"
            f"**Evidence:** {finding['evidence']}\n\n"
            f"**Confidence:** {finding['confidence']}{date}\n\n"
            f"Source: [{finding['source_title']}]({finding['source_url']})"
        )
    if intent.get("requires_comparison") and len(findings) < 2:
        lines.append("\n## Verification Note\nOnly one independently retrieved source was available; comparison claims are not treated as cross-verified.")
    else:
        lines.append("\n## Verification Note\nClaims above are limited to evidence returned by the search service and successfully extracted sources. Each source is shown independently; apparent disagreements are not silently resolved.")
    lines.append("\n## Conclusion\nThe conclusion is limited to the verified evidence listed above.")
    lines.append("\n## Sources\n" + "\n".join(
        f"{index}. [{finding['source_title']}]({finding['source_url']})" for index, finding in enumerate(findings, 1)
    ))
    return "\n".join(lines)


class ResearchScoutAgent:
    """Find and rank candidate sources for the downstream verifier."""

    name = "research_scout"

    def discover(self, queries: List[str], intent: Dict[str, Any], max_iterations: int,
                 step: Any, observations: List[Dict[str, Any]]) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        all_results: List[Dict[str, Any]] = []
        for query in queries[:max(1, min(max_iterations, len(queries)))]:
            result = tavily_search(query, max_results=5)
            step(f"Searching the live web for an intent-specific query: {query}", "tavily_search",
                 {"query": query, "max_results": 5}, result, self.name)
            observations.append({"tool": "tavily_search", "agent": self.name, "input": {"query": query}, "result": result})
            if result.get("status") == "error":
                return [], [{"error": result.get("error", "Search service error.")}]
            all_results.extend(result.get("results", []))
        records = _source_records(all_results)
        return records, _select_sources(records, intent)


class EvidenceVerifierAgent:
    """Extract evidence from selected sources and reject unsupported claims."""

    name = "evidence_verifier"

    def verify(self, records: List[Dict[str, Any]], selected: List[Dict[str, Any]], question: str,
               intent: Dict[str, Any], step: Any, observations: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        for record in selected:
            scraped = scrape_webpage_content(record["url"], max_chars=5000)
            step("A retrieved source is relevant enough for detailed evidence extraction.",
                 "scrape_webpage_content", {"url": record["url"], "max_chars": 5000}, scraped, self.name)
            observations.append({"tool": "scrape_webpage_content", "agent": self.name,
                                 "input": {"url": record["url"]}, "result": scraped})
            if scraped.get("status") == "ok" and scraped.get("content"):
                record["content"] = scraped["content"]
                record["scraped"] = True
        return validate_findings(verify_sources(selected, question, intent), [record["url"] for record in records])


def run_generic_research(question: str, max_iterations: int = 8,
                         event_sink: Optional[Any] = None) -> Dict[str, Any]:
    intent = classify_question(question)
    queries = generate_search_queries(question, intent)
    logger.info("RESEARCH QUESTION: %s", question)
    logger.info("SEARCH QUERIES: %s", queries)
    steps: List[Dict[str, Any]] = []
    observations: List[Dict[str, Any]] = []

    def emit(event: Dict[str, Any]) -> None:
        if event_sink:
            event_sink(event)

    scout = ResearchScoutAgent()
    verifier = EvidenceVerifierAgent()

    def step(thought: str, tool_name: Optional[str] = None, tool_input: Optional[Dict[str, Any]] = None,
             result: Any = None, agent: Optional[str] = None) -> None:
        entry = {
            "step_number": len(steps) + 1,
            "thought": thought,
            "action": "call_tool" if tool_name else "complete",
            "tool_name": tool_name,
            "tool_input": tool_input,
            "observation": result,
            "status": "observed" if tool_name else "completed",
            "agent": agent,
        }
        steps.append(entry)
        emit({"event": "reasoning", "step_number": entry["step_number"], "thought": thought, "action": entry["action"], "agent": agent})
        if tool_name:
            emit({"event": "tool_call", "step_number": entry["step_number"], "tool_name": tool_name, "tool_input": tool_input})
            emit({"event": "observation", "step_number": entry["step_number"], "tool_name": tool_name, "observation": result})

    search_error = None
    direct_url = re.search(r"https?://[^\s)]+", question)
    if direct_url:
        direct_url_value = direct_url.group(0).rstrip(".,;")
        scraped = scrape_webpage_content(direct_url_value, max_chars=5000)
        step("The question contains a direct URL, so I will extract evidence from that page without an unrelated search.", "scrape_webpage_content", {"url": direct_url_value, "max_chars": 5000}, scraped, verifier.name)
        observations.append({"tool": "scrape_webpage_content", "agent": verifier.name, "input": {"url": direct_url_value}, "result": scraped})
        records = [{
            "title": direct_url_value,
            "url": direct_url_value,
            "domain": _domain(direct_url_value),
            "snippet": scraped.get("content", ""),
            "published_date": None,
            "score": 1,
            "content": scraped.get("content", ""),
            "scraped": scraped.get("status") == "ok",
        }]
        if scraped.get("status") != "ok":
            search_error = scraped.get("error", "Webpage scraping failed.")
        selected = records
    else:
        records, selected = scout.discover(queries, intent, max_iterations, step, observations)
        if not records and selected and selected[0].get("error"):
            search_error = selected[0]["error"]
            selected = []

    logger.info("SEARCH RESULTS FOUND: %d; SOURCES SELECTED: %d", len(records), len(selected))
    if not direct_url and selected:
        findings = verifier.verify(records, selected, question, intent, step, observations)
    else:
        findings = validate_findings(verify_sources(selected, question, intent), [record["url"] for record in records])

    retrieved_urls = [record["url"] for record in records]
    logger.info("VERIFIED FINDINGS: %d", len(findings))
    report = render_report(question, intent, findings, search_error, len(selected))
    logger.info("FINAL REPORT GENERATED")
    return {
        "user_goal": question,
        "messages": [],
        "observations": observations,
        "research_steps": steps,
        "competitor_data": {},
        "patent_findings": [],
        "research_papers": [],
        "change_delta": {},
        "prioritized_insights": [],
        "final_answer": report,
        "task_completed": True,
        "iteration_count": len(steps),
        "max_iterations": max_iterations,
        "current_competitor": None,
        "target_competitors": [],
        "monitor_mode": False,
        "intent": intent,
        "search_queries": queries,
        "source_records": records,
        "verified_findings": findings,
        "retrieved_urls": retrieved_urls,
        "verification_notes": ["Unsupported claims are excluded from the final report."],
    }


def stream_generic_research(question: str, max_iterations: int = 8) -> Generator[Dict[str, Any], None, None]:
    events: List[Dict[str, Any]] = [{"event": "goal_received", "user_goal": question}]
    result = run_generic_research(question, max_iterations, events.append)
    yield from events
    yield {
        "event": "final_answer",
        "final_answer": result["final_answer"],
        "prioritized_insights": [],
        "patents": [],
        "research_papers": [],
        "changes": {},
        "sources": result["verified_findings"],
        "total_steps": len(result["research_steps"]),
    }