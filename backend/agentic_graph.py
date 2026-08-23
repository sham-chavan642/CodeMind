"""LangGraph-based adaptive research orchestration for BizIntel AI.

LangGraph is used because its StateGraph/Send primitives provide explicit shared
state, conditional routing, parallel fan-out, and checkpointed graph execution.
"""

from __future__ import annotations

import hashlib
import operator
import re
from typing import Annotated, Any, Callable, Dict, List, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from .business_analysis import synthesize_business_dashboard, understand_business
from .research_engine import (
    _analysis_for,
    _recommendations_for,
    _select_sources,
    _source_records,
    classify_question,
    generate_search_queries,
    render_report,
    validate_findings,
    verify_sources,
)
from . import research_engine
from .tools.google_maps_tool import extract_location_from_text, search_nearby_competitors


class GraphState(TypedDict, total=False):
    user_goal: str
    context: str
    intent: Dict[str, Any]
    business_context: Dict[str, Any]
    plan: List[Dict[str, Any]]
    pending_tasks: List[Dict[str, Any]]
    completed_tasks: Annotated[List[Dict[str, Any]], operator.add]
    observations: Annotated[List[Dict[str, Any]], operator.add]
    research_steps: Annotated[List[Dict[str, Any]], operator.add]
    source_records: List[Dict[str, Any]]
    verified_findings: List[Dict[str, Any]]
    retrieved_urls: List[str]
    conflicts: List[Dict[str, Any]]
    uncertainty: Dict[str, Any]
    recovery_actions: List[str]
    replans: int
    max_iterations: int
    deadlock_signatures: List[str]
    evaluation: Dict[str, Any]
    competitors: List[Dict[str, Any]]
    competitors_status: str
    final_answer: str
    recommendations: List[str]
    prioritized_insights: List[Dict[str, Any]]
    business_dashboard: Dict[str, Any]
    task_completed: bool
    checkpoint: Dict[str, Any]
    agent_pipeline: List[Dict[str, Any]]


AGENT_PIPELINE = [
    {"id": "business_understanding", "number": "01", "name": "Business Understanding", "icon": "brain"},
    {"id": "market_research", "number": "02", "name": "Market Research", "icon": "chart"},
    {"id": "competitor_research", "number": "03", "name": "Competitor Research", "icon": "users"},
    {"id": "pricing_research", "number": "04", "name": "Pricing & Cost Research", "icon": "dollar"},
    {"id": "evidence_verification", "number": "05", "name": "Evidence Verification", "icon": "shield"},
    {"id": "business_analysis", "number": "06", "name": "Business Analysis", "icon": "analytics"},
    {"id": "recommendation", "number": "07", "name": "Recommendation", "icon": "target"},
]


def _emit(sink: Callable[[Dict[str, Any]], None] | None, event: Dict[str, Any]) -> None:
    if sink:
        sink(event)


def _plan(state: GraphState, sink: Callable[[Dict[str, Any]], None] | None) -> Dict[str, Any]:
    question = f"{state.get('context', '')}\n{state['user_goal']}".strip()
    intent = classify_question(question)
    business = understand_business(question, state.get("context", ""))
    location = business.get("search_location") or business.get("location") or extract_location_from_text(question) or ""
    business_type = business.get("business_type") or question
    tasks = [
        {"id": "market", "agent": "research_scout", "query": f"{business_type} market demand trends {location}".strip()},
        {"id": "competitor", "agent": "competitor_research", "query": f"{business_type} competitors {location}".strip()},
        {"id": "pricing", "agent": "pricing_research", "query": f"{business_type} pricing cost margins {location}".strip()},
    ]
    if intent.get("type") == "general_factual_research":
        tasks = tasks[:1]
    if intent.get("requires_comparison"):
        tasks.append({"id": "comparison", "agent": "market_research", "query": f"{question} independent comparison evidence"})
    direct_url = re.search(r"https?://[^\s)]+", question)
    if direct_url:
        tasks = [{"id": "direct_source", "agent": "evidence_verification", "url": direct_url.group(0).rstrip(".,;")}]
    budget = max(1, min(int(state.get("max_iterations", 8)), 8))
    tasks = tasks[:budget]
    signature = hashlib.sha1(repr([(t["id"], t.get("query"), t.get("url")) for t in tasks]).encode()).hexdigest()
    _emit(sink, {"event": "planning", "strategy": "adaptive", "tasks": tasks, "resource_budget": budget})
    return {"intent": intent, "business_context": business, "plan": tasks, "pending_tasks": tasks,
            "replans": state.get("replans", 0), "deadlock_signatures": [signature]}


def _route(state: GraphState) -> List[Send]:
    return [Send("worker", {"task": task, "user_goal": state["user_goal"]}) for task in state.get("pending_tasks", [])]


def _worker(payload: GraphState, sink: Callable[[Dict[str, Any]], None] | None) -> Dict[str, Any]:
    task = payload["task"]
    agent = task["agent"]
    result: Dict[str, Any]
    tool = "scrape_webpage_content" if task.get("url") else "tavily_search"
    tool_input = {"url": task["url"], "max_chars": 5000} if task.get("url") else {"query": task["query"], "max_results": 5}
    try:
        result = research_engine.scrape_webpage_content(**tool_input) if tool == "scrape_webpage_content" else research_engine.tavily_search(**tool_input)
    except Exception as exc:
        result = {"status": "error", "error": str(exc), "results": [], "content": ""}
    failed = result.get("status") == "error"
    recovery: List[str] = []
    if failed:
        recovery.append(f"{agent}: primary {tool} failed; evidence marked uncertain")
        # A direct source can still be retried through the scraper once.
        if task.get("url") and tool == "scrape_webpage_content":
            try:
                retry = research_engine.scrape_webpage_content(task["url"], max_chars=5000)
                if retry.get("status") == "ok":
                    result, failed = retry, False
                    recovery.append(f"{agent}: scraper retry recovered the source")
            except Exception:
                pass
    observation = {"tool": tool, "agent": agent, "input": tool_input, "result": result, "failed": failed}
    step = {"step_number": 0, "thought": f"Adaptive worker selected {tool} for {agent}.", "action": "call_tool",
            "tool_name": tool, "tool_input": tool_input, "observation": result, "status": "observed", "agent": agent}
    _emit(sink, {"event": "tool_call", "tool_name": tool, "tool_input": tool_input, "agent": agent})
    _emit(sink, {"event": "observation", "tool_name": tool, "observation": result, "agent": agent})
    return {"completed_tasks": [{"task": task, "result": result, "failed": failed, "recovery": recovery}],
            "observations": [observation], "research_steps": [step]}


def _collect(state: GraphState, sink: Callable[[Dict[str, Any]], None] | None) -> Dict[str, Any]:
    completed = state.get("completed_tasks", [])
    raw: List[Dict[str, Any]] = []
    competitors: List[Dict[str, Any]] = []
    competitor_status = "unavailable"
    recovery = list(state.get("recovery_actions", []))
    for item in completed:
        result = item.get("result") or {}
        recovery.extend(item.get("recovery", []))
        raw.extend(result.get("results", []))
        if item.get("task", {}).get("id") == "competitor":
            maps = search_nearby_competitors(state.get("business_context", {}).get("business_type", state["user_goal"]), state.get("business_context", {}).get("search_location"))
            competitors, competitor_status = maps.get("competitors", []), maps.get("status", "unavailable")
            if competitor_status != "ok":
                recovery.append("competitor_research: Maps unavailable; retained web competitor evidence")
    records = _source_records(raw)
    selected = _select_sources(records, state.get("intent", {}))
    _emit(sink, {"event": "evidence_collected", "sources": len(records), "failed_recoveries": len(recovery)})
    return {"source_records": records, "competitors": competitors, "competitors_status": competitor_status,
            "recovery_actions": recovery, "pending_tasks": [], "plan": selected}


def _verify(state: GraphState, sink: Callable[[Dict[str, Any]], None] | None) -> Dict[str, Any]:
    selected = state.get("plan", [])
    findings: List[Dict[str, Any]] = []
    observations: List[Dict[str, Any]] = []
    steps: List[Dict[str, Any]] = []
    for record in selected:
        try:
            scraped = research_engine.scrape_webpage_content(record["url"], max_chars=5000)
        except Exception as exc:
            scraped = {"status": "error", "content": "", "error": str(exc), "url": record["url"]}
        observations.append({"tool": "scrape_webpage_content", "agent": "evidence_verifier", "input": {"url": record["url"]}, "result": scraped})
        steps.append({"step_number": 0, "thought": "Evidence verifier is checking the selected source content.", "action": "call_tool",
                  "tool_name": "scrape_webpage_content", "tool_input": {"url": record["url"], "max_chars": 5000},
                  "observation": scraped, "status": "observed", "agent": "evidence_verifier"})
        if scraped.get("status") == "ok" and scraped.get("content"):
            record["content"], record["scraped"] = scraped["content"], True
        else:
            record["scrape_failed"] = True
    processed = [r for r in selected if r.get("scraped")]
    findings = validate_findings(verify_sources(processed, state["user_goal"], state.get("intent", {})), [r["url"] for r in state.get("source_records", [])])
    return {"verified_findings": findings, "retrieved_urls": [r["url"] for r in processed],
            "source_records": processed, "observations": observations, "research_steps": steps}


def _evaluate(state: GraphState, sink: Callable[[Dict[str, Any]], None] | None) -> Dict[str, Any]:
    findings = state.get("verified_findings", [])
    failed = [o for o in state.get("observations", []) if o.get("result", {}).get("status") == "error"]
    domains = {f.get("source_domain") for f in findings if f.get("source_domain")}
    complete = len(findings) >= 2 and len(domains) >= 1
    # Detect competing numeric claims and lower confidence instead of choosing silently.
    numbers = {}
    conflicts = []
    for finding in findings:
        values = re.findall(r"\b\d+(?:\.\d+)?%?\b", finding.get("evidence", ""))
        for value in values:
            numbers.setdefault(value.rstrip("%"), []).append(finding.get("source_domain"))
    if len(numbers) > 1 and len(findings) > 1:
        conflicts.append({"topic": "numeric evidence", "values": list(numbers), "sources": list(numbers.values())})
    uncertainty = {"level": "low" if complete and not conflicts else "medium" if complete else "high",
                   "verified_sources": len(findings), "failed_tools": len(failed), "conflicts": len(conflicts)}
    replan = (not complete and state.get("replans", 0) < 1
              and state.get("max_iterations", 8) > 2
              and state.get("max_iterations", 8) > len(state.get("research_steps", [])))
    evaluation = {"complete": complete, "replan_required": replan, "reason": "insufficient independent evidence" if replan else "evidence threshold evaluated"}
    _emit(sink, {"event": "self_evaluation", "evaluation": evaluation, "uncertainty": uncertainty})
    return {"conflicts": conflicts, "uncertainty": uncertainty, "evaluation": evaluation}


def _replan(state: GraphState, sink: Callable[[Dict[str, Any]], None] | None) -> Dict[str, Any]:
    failed_queries = [o.get("input", {}).get("query") for o in state.get("observations", []) if o.get("result", {}).get("status") == "error"]
    tasks = [{"id": "fallback", "agent": "research_scout", "query": f"{state['user_goal']} official source independent evidence"}]
    signature = hashlib.sha1(repr(tasks).encode()).hexdigest()
    if signature in state.get("deadlock_signatures", []):
        return {"pending_tasks": [], "recovery_actions": ["deadlock detected: repeated fallback plan suppressed"]}
    _emit(sink, {"event": "replanning", "reason": "self-evaluation requested stronger evidence", "failed_queries": failed_queries})
    return {"pending_tasks": tasks, "replans": state.get("replans", 0) + 1,
            "deadlock_signatures": state.get("deadlock_signatures", []) + [signature]}


def _next_after_evaluate(state: GraphState) -> str:
    return "replan" if state.get("evaluation", {}).get("replan_required") else "synthesize"


def _synthesize(state: GraphState, sink: Callable[[Dict[str, Any]], None] | None) -> Dict[str, Any]:
    findings = state.get("verified_findings", [])
    intent = state.get("intent", {})
    report = render_report(state["user_goal"], intent, findings, None if findings else "No verified evidence", len(findings), 0)
    # Use the configured GPT provider for the natural-language answer, but only
    # after the evidence verifier has produced source-backed findings.
    if findings:
        try:
            llm_report = research_engine._llm_synthesis(state["user_goal"], intent, findings)
            if llm_report:
                report = llm_report
        except Exception as exc:
            _emit(sink, {"event": "llm_fallback", "message": str(exc)})
    dashboard = synthesize_business_dashboard(state["user_goal"], state.get("business_context", {}), findings, state.get("competitors", []), state.get("competitors_status", "unavailable"))
    insights = dashboard.get("ai_insights") or _analysis_for(intent, findings)
    return {"final_answer": report, "business_dashboard": dashboard,
            "recommendations": dashboard.get("recommendations") or _recommendations_for(intent, findings),
            "prioritized_insights": [{"insight": item} for item in insights], "task_completed": bool(findings)}


def build_graph(sink: Callable[[Dict[str, Any]], None] | None = None):
    graph = StateGraph(GraphState)
    graph.add_node("plan", lambda state: _plan(state, sink))
    graph.add_node("worker", lambda state: _worker(state, sink))
    graph.add_node("collect", lambda state: _collect(state, sink))
    graph.add_node("verify", lambda state: _verify(state, sink))
    graph.add_node("evaluate", lambda state: _evaluate(state, sink))
    graph.add_node("replan", lambda state: _replan(state, sink))
    graph.add_node("synthesize", lambda state: _synthesize(state, sink))
    graph.add_edge(START, "plan")
    graph.add_conditional_edges("plan", _route, ["worker"])
    graph.add_edge("worker", "collect")
    graph.add_edge("collect", "verify")
    graph.add_edge("verify", "evaluate")
    graph.add_conditional_edges("evaluate", _next_after_evaluate, {"replan": "replan", "synthesize": "synthesize"})
    graph.add_conditional_edges("replan", _route, ["worker"])
    graph.add_edge("synthesize", END)
    return graph.compile(checkpointer=MemorySaver())


def run_adaptive_research(user_goal: str, max_iterations: int = 8, context: str = "", event_sink: Callable[[Dict[str, Any]], None] | None = None) -> Dict[str, Any]:
    app = build_graph(event_sink)
    config = {"configurable": {"thread_id": hashlib.sha1(user_goal.encode()).hexdigest()}}
    state = app.invoke({"user_goal": user_goal, "context": context, "max_iterations": max_iterations,
                        "completed_tasks": [], "observations": [], "research_steps": []}, config=config)
    state["iteration_count"] = len(state.get("research_steps", []))
    state["checkpoint"] = {"enabled": True, "backend": "MemorySaver", "thread_id": config["configurable"]["thread_id"], "replans": state.get("replans", 0)}
    state["agent_pipeline"] = AGENT_PIPELINE
    state["messages"] = []
    state["competitor_data"] = {"local": state.get("competitors", []), "maps_status": state.get("competitors_status", "unavailable")}
    state["patent_findings"], state["research_papers"], state["change_delta"] = [], [], {}
    state["search_queries"] = generate_search_queries(user_goal, state.get("intent", {}))
    state["verification_notes"] = ["Conflicting evidence is surfaced and lowers confidence.", *state.get("recovery_actions", [])]
    return state
