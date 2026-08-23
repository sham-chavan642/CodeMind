"""Seven-agent BizIntel AI business research pipeline."""

import logging
import re
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Generator, List, Optional

from .business_analysis import synthesize_business_dashboard, understand_business
from .research_engine import (
    EvidenceVerifierAgent,
    ResearchScoutAgent,
    _analysis_for,
    _recommendations_for,
    classify_question,
    generate_search_queries,
    render_report,
    _llm_synthesis,
)
from .tools.google_maps_tool import extract_location_from_text, search_nearby_competitors
from .tools.web_search import tavily_search

logger = logging.getLogger(__name__)

AGENT_PIPELINE = [
    {"id": "business_understanding", "number": "01", "name": "Business Understanding", "icon": "brain"},
    {"id": "market_research", "number": "02", "name": "Market Research", "icon": "chart"},
    {"id": "competitor_research", "number": "03", "name": "Competitor Research", "icon": "users"},
    {"id": "pricing_research", "number": "04", "name": "Pricing & Cost Research", "icon": "dollar"},
    {"id": "evidence_verification", "number": "05", "name": "Evidence Verification", "icon": "shield"},
    {"id": "business_analysis", "number": "06", "name": "Business Analysis", "icon": "analytics"},
    {"id": "recommendation", "number": "07", "name": "Recommendation", "icon": "target"},
]


def _emit_agent(
    sink: Optional[Callable[[Dict[str, Any]], None]],
    agent_id: str,
    state: str,
    message: str = "",
) -> None:
    if not sink:
        return
    agent = next((a for a in AGENT_PIPELINE if a["id"] == agent_id), None)
    sink({
        "event": "agent_status",
        "agent_id": agent_id,
        "agent_name": agent["name"] if agent else agent_id,
        "agent_number": agent["number"] if agent else "",
        "state": state,
        "message": message,
    })


def _market_queries(question: str, business_ctx: Dict[str, Any]) -> List[str]:
    loc = business_ctx.get("search_location") or business_ctx.get("location") or ""
    btype = business_ctx.get("business_type") or question
    queries = [
        f"{btype} market size trends demand {loc}".strip(),
        f"{btype} industry growth opportunities {datetime.now(timezone.utc).year}",
    ]
    return list(dict.fromkeys(q for q in queries if q.strip()))


def _competitor_queries(question: str, business_ctx: Dict[str, Any]) -> List[str]:
    loc = business_ctx.get("search_location") or business_ctx.get("location") or ""
    btype = business_ctx.get("business_type") or question
    return list(dict.fromkeys([
        f"{btype} competitors {loc}".strip(),
        f"top {btype} businesses near {loc}".strip(),
    ]))


def _pricing_queries(question: str, business_ctx: Dict[str, Any]) -> List[str]:
    loc = business_ctx.get("search_location") or business_ctx.get("location") or ""
    btype = business_ctx.get("business_type") or question
    return list(dict.fromkeys([
        f"{btype} pricing cost startup budget {loc}".strip(),
        f"{btype} average price margin operating costs",
    ]))


def run_business_research(
    question: str,
    max_iterations: int = 8,
    event_sink: Optional[Callable[[Dict[str, Any]], None]] = None,
    context: str = "",
) -> Dict[str, Any]:
    """Execute the full 7-agent business research workflow."""
    search_question = f"{context}\n{question}".strip() if context else question
    intent = classify_question(search_question)
    steps: List[Dict[str, Any]] = []
    observations: List[Dict[str, Any]] = []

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
        if event_sink:
            event_sink({"event": "reasoning", "step_number": entry["step_number"], "thought": thought,
                        "action": entry["action"], "agent": agent})
            if tool_name:
                event_sink({"event": "tool_call", "step_number": entry["step_number"],
                            "tool_name": tool_name, "tool_input": tool_input})
                event_sink({"event": "observation", "step_number": entry["step_number"],
                            "tool_name": tool_name, "observation": result})

    for agent in AGENT_PIPELINE:
        _emit_agent(event_sink, agent["id"], "queued")

    # Agent 1: Business Understanding
    _emit_agent(event_sink, "business_understanding", "in_progress", "Understanding business idea...")
    business_ctx = understand_business(search_question, context)
    step("Parsed the business idea into structured context for downstream agents.", agent="business_understanding")
    _emit_agent(event_sink, "business_understanding", "complete", "Business context extracted.")

    location = (
        business_ctx.get("search_location")
        or business_ctx.get("location")
        or extract_location_from_text(search_question)
    )

    scout = ResearchScoutAgent()
    verifier = EvidenceVerifierAgent()
    all_records: List[Dict[str, Any]] = []
    search_error = None

    # Agent 2: Market Research
    _emit_agent(event_sink, "market_research", "in_progress", "Searching market trends...")
    market_queries = _market_queries(search_question, business_ctx)
    for query in market_queries[:2]:
        result = tavily_search(query, max_results=5)
        step(f"Market research query: {query}", "tavily_search", {"query": query}, result, "market_research")
        observations.append({"tool": "tavily_search", "agent": "market_research", "input": {"query": query}, "result": result})
        if result.get("status") == "error" and not all_records:
            search_error = result.get("error")
        all_records.extend(result.get("results", []))
    _emit_agent(event_sink, "market_research", "complete", f"Found {len(all_records)} market signals.")

    # Agent 3: Competitor Research
    _emit_agent(event_sink, "competitor_research", "in_progress", "Finding local competitors...")
    maps_result = search_nearby_competitors(
        business_ctx.get("business_type") or search_question,
        location=location,
    )
    step("Searching Google Maps / Places for nearby competitors.", "google_maps_search",
         {"query": search_question, "location": location}, maps_result, "competitor_research")
    observations.append({"tool": "google_maps_search", "agent": "competitor_research",
                           "input": {"location": location}, "result": maps_result})

    comp_queries = _competitor_queries(search_question, business_ctx)
    for query in comp_queries[:2]:
        result = tavily_search(query, max_results=4)
        step(f"Competitor web research: {query}", "tavily_search", {"query": query}, result, "competitor_research")
        observations.append({"tool": "tavily_search", "agent": "competitor_research", "input": {"query": query}, "result": result})
        if result.get("status") != "error":
            all_records.extend(result.get("results", []))
    competitors = maps_result.get("competitors", [])
    comp_status = maps_result.get("status", "unavailable")
    _emit_agent(event_sink, "competitor_research", "complete",
                f"{len(competitors)} local competitors" if comp_status == "ok" else "Web competitors researched.")

    # Agent 4: Pricing Research
    _emit_agent(event_sink, "pricing_research", "in_progress", "Analyzing pricing...")
    for query in _pricing_queries(search_question, business_ctx)[:2]:
        result = tavily_search(query, max_results=4)
        step(f"Pricing research: {query}", "tavily_search", {"query": query}, result, "pricing_research")
        observations.append({"tool": "tavily_search", "agent": "pricing_research", "input": {"query": query}, "result": result})
        if result.get("status") != "error":
            all_records.extend(result.get("results", []))
    _emit_agent(event_sink, "pricing_research", "complete", "Pricing signals collected.")

    # Dedupe and select sources for verification
    from .research_engine import _source_records, _select_sources
    records = _source_records(all_records)
    selected = _select_sources(records, intent)

    # Agent 5: Evidence Verification
    _emit_agent(event_sink, "evidence_verification", "in_progress", "Verifying evidence...")
    failed_count = 0
    if selected:
        findings = verifier.verify(records, selected, search_question, intent, step, observations)
        failed_count = sum(1 for record in selected if record.get("scrape_failed"))
    else:
        findings = []
    processed = [r for r in selected if r.get("scraped")]
    retrieved_urls = [r["url"] for r in processed]
    _emit_agent(event_sink, "evidence_verification", "complete",
                f"{len(findings)} verified finding(s), {failed_count} source(s) skipped.")

    # Agent 6: Business Analysis
    _emit_agent(event_sink, "business_analysis", "in_progress", "Analyzing opportunity...")
    dashboard = synthesize_business_dashboard(
        search_question, business_ctx, findings, competitors, comp_status
    )
    dashboard["competitors"] = competitors if comp_status == "ok" else []
    dashboard["competitors_unavailable"] = comp_status != "ok"
    dashboard["competitors_status_message"] = (
        "Local competitor data unavailable" if comp_status != "ok" else ""
    )
    step("Synthesized SWOT, risk indicators, and opportunity score from verified evidence.",
         agent="business_analysis")
    _emit_agent(event_sink, "business_analysis", "complete", "Business analysis complete.")

    # Agent 7: Recommendation
    _emit_agent(event_sink, "recommendation", "in_progress", "Generating recommendations...")
    insights = dashboard.get("ai_insights") or _analysis_for(intent, findings)
    recommendations = dashboard.get("recommendations") or _recommendations_for(intent, findings)
    report = render_report(search_question, intent, findings, search_error, len(processed), failed_count)
    llm_report = _llm_synthesis(search_question, intent, findings) if findings else None
    if llm_report:
        report = llm_report
    step("Generated actionable recommendations and final decision report.", agent="recommendation")
    _emit_agent(event_sink, "recommendation", "complete", "Recommendations ready.")

    if not findings and search_error:
        report = (
            "We couldn't retrieve enough reliable information to evaluate this business idea right now. "
            "Please try again with a more specific business and location."
        )

    return {
        "user_goal": question,
        "messages": [],
        "observations": observations,
        "research_steps": steps,
        "competitor_data": {"local": competitors, "maps_status": comp_status},
        "patent_findings": [],
        "research_papers": [],
        "change_delta": {},
        "prioritized_insights": [{"insight": i} for i in (insights if isinstance(insights, list) else [insights])],
        "recommendations": recommendations if isinstance(recommendations, list) else [recommendations],
        "final_answer": report,
        "task_completed": True,
        "iteration_count": len(steps),
        "max_iterations": max_iterations,
        "current_competitor": None,
        "target_competitors": [c.get("name") for c in competitors[:5]],
        "monitor_mode": False,
        "intent": intent,
        "search_queries": generate_search_queries(search_question, intent),
        "source_records": processed,
        "verified_findings": findings,
        "retrieved_urls": retrieved_urls,
        "verification_notes": [
            "Unsupported claims are excluded from the final report.",
            f"{failed_count} source(s) failed scraping and were excluded." if failed_count else "",
        ],
        "business_context": business_ctx,
        "business_dashboard": dashboard,
        "agent_pipeline": AGENT_PIPELINE,
    }


def stream_business_research(
    question: str,
    max_iterations: int = 8,
    context: str = "",
) -> Generator[Dict[str, Any], None, None]:
    events: List[Dict[str, Any]] = [{"event": "goal_received", "user_goal": question}]
    result = run_business_research(question, max_iterations, events.append, context)
    yield from events
    dashboard = result.get("business_dashboard", {})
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
        "business_dashboard": dashboard,
        "business_context": result.get("business_context", {}),
        "agent_pipeline": result.get("agent_pipeline", AGENT_PIPELINE),
    }
