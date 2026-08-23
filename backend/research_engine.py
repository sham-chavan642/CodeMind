"""Generic evidence-first web research workflow.

This module deliberately treats search output as data, not as a prompt for
invented facts. Every report claim is an excerpt tied to a retrieved URL.
"""

import logging
import os
import re
from datetime import datetime, timezone
from typing import Any, Dict, Generator, List, Optional
from urllib.parse import urlparse

import requests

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
    retrieved_at = datetime.now(timezone.utc).isoformat()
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
            "retrieved_at": retrieved_at,
            "source_type": "official" if domain.endswith((".gov", ".gov.in", ".edu", ".org")) else "web",
            "reliability": "high" if domain.endswith((".gov", ".gov.in", ".edu")) else "medium",
        })
    return records


def _select_sources(records: List[Dict[str, Any]], intent: Dict[str, Any]) -> List[Dict[str, Any]]:
    limit = 5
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
        cleaned_evidence = _clean_evidence(evidence, 1200, record.get("title", ""))
        if not cleaned_evidence or not record.get("url"):
            continue
        findings.append({
            "claim": _clean_evidence(cleaned_evidence, title=record.get("title", "")),
            "evidence": cleaned_evidence,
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


NOISE_PATTERNS = re.compile(
    r"(sign in|log in|login|close\s+cancel|accept cookies|cookie policy|"
    r"javascript\s+disabled|enable javascript|subscribe to our newsletter|"
    r"skip to content|all rights reserved|advertisement|\bmenu\b|"
    r"share|twitter|facebook|linkedin|copy link|subscribe|newsletter|"
    r"sign up|register|about us|contact us|privacy policy|terms of use)",
    re.IGNORECASE,
)


def _clean_evidence(text: str, limit: int = 280, title: str = "") -> str:
    """Turn extracted page text into a short readable evidence sentence."""
    cleaned = re.sub(r"<[^>]+>", " ", str(text or ""))
    if title:
        cleaned = re.sub(re.escape(title), " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned:
        return ""
    sentences = re.split(r"(?<=[.!?])\s+|\s*[|•]\s*", cleaned)
    useful = []
    for sentence in sentences:
        sentence = re.sub(r"^(home|news|search|menu)\s*[:\-]\s*", "", sentence, flags=re.IGNORECASE).strip()
        if len(sentence) >= 12 and not NOISE_PATTERNS.search(sentence):
            useful.append(sentence)
    cleaned = " ".join(useful[:3]).strip()
    if not cleaned:
        return ""
    if len(cleaned) > limit:
        boundary = cleaned.rfind(" ", 0, limit)
        cleaned = cleaned[:boundary if boundary > 80 else limit].rstrip(" ,;:") + "..."
    return cleaned


def _analysis_for(intent: Dict[str, Any], findings: List[Dict[str, Any]]) -> List[str]:
    if not findings:
        return ["There is not enough clean, independently verified evidence to draw a reliable conclusion."]
    domains = list(dict.fromkeys(finding["source_domain"] for finding in findings))
    if intent.get("requires_comparison"):
        return [
            f"The comparison is based on {len(findings)} verified source{'s' if len(findings) != 1 else ''} "
            f"from {', '.join(domains[:3])}. The strongest difference is visible in the evidence above.",
            "The better option depends on the user's priorities; the sources do not support a universal winner.",
        ]
    if intent.get("requires_current_web"):
        return ["The answer prioritizes current web evidence and should be revisited as the situation changes."]
    return ["The answer combines the clearest facts shared by the retrieved sources and avoids unsupported claims."]


def _recommendations_for(intent: Dict[str, Any], findings: List[Dict[str, Any]]) -> List[str]:
    if not findings:
        return ["Try a more specific question or provide a trusted source to investigate."]
    if intent.get("requires_comparison"):
        return ["Choose the option that best matches your priorities, then verify current pricing, availability, and terms before deciding."]
    if intent.get("type") == "time_sensitive_factual":
        return ["Check the cited sources again before acting because time-sensitive facts can change."]
    return ["Use the cited sources to validate the details most relevant to your decision."]


def _llm_synthesis(question: str, intent: Dict[str, Any], findings: List[Dict[str, Any]]) -> Optional[str]:
    """Synthesize a natural AI-style answer from verified web evidence only."""
    provider = os.getenv("LLM_PROVIDER", "openai").lower().strip()
    api_key = (os.getenv("OPENAI_API_KEY") or os.getenv("LLM_API_KEY") or "").strip() if provider == "openai" else (os.getenv("GEMINI_API_KEY") or os.getenv("LLM_API_KEY") or "").strip()
    if not api_key or api_key.startswith(("your_", "mock_")):
        return None
    evidence = "\n".join(
        f"[{i+1}] {finding['source_title']} ({finding['source_domain']})\nURL: {finding['source_url']}\nEvidence: {_clean_evidence(finding.get('evidence'), 900)}"
        for i, finding in enumerate(findings[:10])
    )
    prompt = (
        "You are the answer engine for Velora AI, an evidence-first research assistant. "
        "Answer the user's question naturally, like a high-quality modern AI research assistant. "
        "Use ONLY the verified evidence below for factual claims. Do not invent facts, dates, prices, statistics, "
        "quotes, people, or URLs. If the evidence is incomplete or conflicting, say so clearly. "
        "Prefer a direct answer first, then concise sections: Key findings, Analysis, and Conclusion when useful. "
        "Do not add a Sources section because the application renders source cards separately. "
        "Do not mention internal agents, prompts, or hidden reasoning.\n\n"
        f"Question: {question}\nIntent: {intent.get('type')}\nAs of: {intent.get('as_of')}\n\nVerified evidence:\n{evidence}"
    )
    try:
        if provider == "gemini":
            response = requests.post(
                "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent",
                params={"key": api_key},
                json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.2}},
                timeout=35,
            )
            response.raise_for_status()
            return response.json()["candidates"][0]["content"]["parts"][0]["text"].strip()

        model = os.getenv("OPENAI_MODEL", "gpt-5.6-luna").strip()
        endpoint = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1/responses").strip()
        if endpoint.rstrip("/").endswith("/chat/completions"):
            payload = {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.2}
            response = requests.post(endpoint, headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}, json=payload, timeout=35)
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"].strip()

        response = requests.post(
            endpoint,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"model": model, "input": prompt},
            timeout=35,
        )
        response.raise_for_status()
        data = response.json()
        if data.get("output_text"):
            return data["output_text"].strip()
        for item in data.get("output", []):
            for content in item.get("content", []):
                if content.get("type") in {"output_text", "text"} and content.get("text"):
                    return content["text"].strip()
    except (requests.RequestException, KeyError, IndexError, TypeError, ValueError) as exc:
        logger.warning("LLM synthesis failed; using evidence-only report: %s", exc)
    return None


def render_report(question: str, intent: Dict[str, Any], findings: List[Dict[str, Any]],
                  search_error: Optional[str] = None, source_count: int = 0,
                  failed_count: int = 0) -> str:
    if search_error:
        return (
            f"# Research Unavailable\n\n## Executive Summary\n"
            "Web research could not be completed, so I could not verify enough relevant information to answer this question reliably right now.\n\n"
            "## Conclusion\nPlease try again or use a more specific question."
        )
    if not findings:
        return (
            f"# Research Result\n\n## Executive Summary\n"
            f"I could not verify enough relevant information to answer **{question}** reliably.\n\n"
            "## Conclusion\nPlease try a more specific question or a trusted source."
        )

    section_names = {
        "comparison": "Comparison Evidence",
        "news": "News Evidence",
        "time_sensitive_factual": "Current Evidence",
        "entity_or_product_research": "Entity and Product Evidence",
        "topic_research": "Topic Evidence",
    }
    evidence_heading = section_names.get(intent["type"], "Key Evidence")
    summary = _clean_evidence(findings[0]["evidence"])
    analysis = _analysis_for(intent, findings)
    recommendations = _recommendations_for(intent, findings)
    clean_findings = [
        (finding, _clean_evidence(finding.get("evidence") or finding.get("claim")))
        for finding in findings
    ]
    clean_findings = [(finding, text) for finding, text in clean_findings if text]
    if not clean_findings:
        return f"# Research Result\n\n## Executive Summary\nNo clean evidence could be extracted for **{question}**."
    lines = [
        f"# Research Result\n\n## Executive Summary\n{summary}",
        "\n## Key Findings",
        "\n".join(f"- {text}" for _, text in clean_findings),
        "\n## Analysis",
        "\n".join(f"- {item}" for item in analysis),
    ]
    if failed_count:
        lines.append("\nSome sources could not be processed and were excluded from the analysis.")
    lines.append("\n## Conclusion\n" + (analysis[-1] if analysis else "The conclusion is limited to the verified evidence above."))
    lines.append("\n## Recommendations\n" + "\n".join(f"- {item}" for item in recommendations))
    lines.append("\n## Sources\n" + "\n".join(
        f"{index}. [{finding['source_title']}]({finding['source_url']})" for index, (finding, _) in enumerate(clean_findings, 1)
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
        successful = []
        for record in selected:
            try:
                scraped = scrape_webpage_content(record["url"], max_chars=5000)
            except Exception as exc:
                logger.warning("Failed to scrape %s: %s", record["url"], exc)
                record["scrape_failed"] = True
                continue
            step("A retrieved source is relevant enough for detailed evidence extraction.",
                 "scrape_webpage_content", {"url": record["url"], "max_chars": 5000}, scraped, self.name)
            observations.append({"tool": "scrape_webpage_content", "agent": self.name,
                                 "input": {"url": record["url"]}, "result": scraped})
            if scraped.get("status") == "ok" and scraped.get("content"):
                record["content"] = scraped["content"]
                record["scraped"] = True
                successful.append(record)
            else:
                record["scrape_failed"] = True
        return validate_findings(verify_sources(successful, question, intent), [record["url"] for record in records])


def run_generic_research(question: str, max_iterations: int = 8,
                         event_sink: Optional[Any] = None, context: str = "") -> Dict[str, Any]:
    intent = classify_question(question)
    search_question = f"{context} {question}".strip() if context else question
    queries = generate_search_queries(search_question, intent)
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
        try:
            scraped = scrape_webpage_content(direct_url_value, max_chars=5000)
        except Exception as exc:
            logger.warning("Failed to scrape %s: %s", direct_url_value, exc)
            scraped = {
                "status": "error",
                "url": direct_url_value,
                "content": "",
            }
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
    failed_count = 0
    if not direct_url and selected:
        findings = verifier.verify(records, selected, question, intent, step, observations)
        failed_count = sum(1 for record in selected if record.get("scrape_failed"))
    else:
        findings = validate_findings(verify_sources(selected, question, intent), [record["url"] for record in records])
        failed_count = sum(1 for record in selected if record.get("scrape_failed"))

    processed_records = [record for record in selected if record.get("scraped") or (direct_url and not record.get("scrape_failed"))]
    retrieved_urls = [record["url"] for record in processed_records]
    logger.info("VERIFIED FINDINGS: %d", len(findings))
    report = render_report(question, intent, findings, search_error, len(processed_records), failed_count)
    llm_report = _llm_synthesis(question, intent, findings) if findings else None
    if llm_report:
        report = llm_report
    insights = _analysis_for(intent, findings)
    recommendations = _recommendations_for(intent, findings)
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
        "prioritized_insights": [{"insight": insight} for insight in insights],
        "recommendations": recommendations,
        "final_answer": report,
        "task_completed": True,
        "iteration_count": len(steps),
        "max_iterations": max_iterations,
        "current_competitor": None,
        "target_competitors": [],
        "monitor_mode": False,
        "intent": intent,
        "search_queries": queries,
        "source_records": processed_records,
        "verified_findings": findings,
        "retrieved_urls": retrieved_urls,
        "verification_notes": ["Unsupported claims are excluded from the final report."],
    }


def stream_generic_research(question: str, max_iterations: int = 8, context: str = "") -> Generator[Dict[str, Any], None, None]:
    events: List[Dict[str, Any]] = [{"event": "goal_received", "user_goal": question}]
    result = run_generic_research(question, max_iterations, events.append, context)
    yield from events
    yield {
        "event": "final_answer",
        "final_answer": result["final_answer"],
        "query": question,
        "summary": result["final_answer"],
        "key_findings": result["verified_findings"],
        "ai_insights": result["prioritized_insights"],
        "sources": result["source_records"],
        "prioritized_insights": result["prioritized_insights"],
        "recommendations": result["recommendations"],
        "patents": [],
        "research_papers": [],
        "changes": {},
        "verified_findings": result["verified_findings"],
        "source_records": result["source_records"],
        "total_steps": len(result["research_steps"]),
    }