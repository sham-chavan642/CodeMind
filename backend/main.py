import os
import json
import asyncio
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse, Response
from pydantic import BaseModel, Field

from .agent import run_research_agent, stream_research_agent
from .tools.database_tool import (
    get_all_tracked_competitors,
    init_database,
    save_research_log,
    get_research_logs,
)
from .tools.change_detection_tool import detect_competitor_changes
from .memory import context_for, forget, recall, remember


# ============================================================
# LOGGING
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

logger = logging.getLogger("competitor_agent_api")


# ============================================================
# PATHS
# ============================================================

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")


# ============================================================
# FASTAPI APP
# ============================================================

app = FastAPI(
    title="Autonomous Research & Competitor Intelligence Agent API",
    description=(
        "Autonomous ReAct AI agent continuously gathering, "
        "analyzing, and prioritizing intelligence across "
        "Research, Patents, Competitors, and News."
    ),
    version="2.0.0",
)


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# MONITORING RADAR STATE
# ============================================================

MONITOR_STATE = {
    "is_active": False,
    "target_competitors": [],
    "last_sweep": None,
    "sweep_count": 0,
    "recent_alerts": [],
}


# ============================================================
# REQUEST / RESPONSE MODELS
# ============================================================

class ResearchRequest(BaseModel):
    goal: str = Field(
        ...,
        description=(
            "The user's research objective, for example: "
            "A user's research objective."
        ),
    )

    max_iterations: Optional[int] = Field(
        8,
        description="Maximum number of reasoning and tool execution iterations",
    )
    conversation_id: str = Field("default", min_length=1, max_length=100)


class MonitorRequest(BaseModel):
    competitors: List[str] = Field(
        default_factory=list,
        description="List of competitors to monitor continuously",
    )


class MemoryRequest(BaseModel):
    conversation_id: str = Field("default", min_length=1, max_length=100)
    memory_key: str = Field(..., min_length=1, max_length=100)
    value: Any
    category: str = Field("general", max_length=50)


class ResearchResponse(BaseModel):
    user_goal: str
    final_answer: str
    query: str
    summary: str
    key_findings: list
    ai_insights: list
    sources: list
    task_completed: bool
    total_steps: int
    research_steps: list
    observations: list
    prioritized_insights: Optional[list] = None
    recommendations: Optional[list] = None
    patent_findings: Optional[list] = None
    research_papers: Optional[list] = None
    change_delta: Optional[dict] = None
    intent: Optional[dict] = None
    search_queries: Optional[list] = None
    source_records: Optional[list] = None
    verified_findings: Optional[list] = None
    retrieved_urls: Optional[list] = None
    verification_notes: Optional[list] = None
    uncertainty: Optional[dict] = None
    conflicts: Optional[list] = None
    recovery_actions: Optional[list] = None
    business_dashboard: Optional[dict] = None
    business_context: Optional[dict] = None
    agent_pipeline: Optional[list] = None


# ============================================================
# STARTUP
# ============================================================

@app.on_event("startup")
def on_startup():
    """
    Initialize database when FastAPI starts.
    """
    try:
        init_database()
        logger.info("Database initialized successfully.")
        logger.info("Autonomous Intelligence Agent ready.")
    except Exception as exc:
        logger.exception("Database initialization failed: %s", exc)


# ============================================================
# ROOT / FRONTEND
# ============================================================

if os.path.isdir(FRONTEND_DIR):

    app.mount(
        "/frontend",
        StaticFiles(directory=FRONTEND_DIR),
        name="frontend",
    )

    # Keep the existing asset URL working for older clients and bookmarks.
    app.mount(
        "/static",
        StaticFiles(directory=FRONTEND_DIR),
        name="static",
    )

    @app.get("/")
    def serve_frontend():
        """
        Serve frontend index.html.
        """
        index_file = os.path.join(FRONTEND_DIR, "index.html")

        if not os.path.exists(index_file):
            raise HTTPException(
                status_code=404,
                detail="Frontend index.html not found.",
            )

        return FileResponse(index_file)


else:

    logger.warning(
        "Frontend directory not found: %s",
        FRONTEND_DIR,
    )


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/api/health")
def health_check():
    """
    Health check endpoint.
    """

    return {
        "status": "healthy",
        "service": "BizIntel AI — Multi-Agent Business Research & Decision System",
        "version": "3.0.0",
        "frontend": os.path.isdir(FRONTEND_DIR),
        "capabilities": [
            "7-Agent Business Research Pipeline",
            "Gemini Business Analysis",
            "Tavily Web Research",
            "Google Maps Local Competitors",
            "Evidence Verification",
            "SWOT & Risk Analysis",
            "Opportunity Scoring",
            "Context & Memory Management",
            "Live SSE Event Streaming",
        ],
    }


# ============================================================
# SYNCHRONOUS RESEARCH
# ============================================================

@app.post(
    "/api/research/run",
    response_model=ResearchResponse,
)
def execute_research(request: ResearchRequest):
    """
    Execute the multi-source ReAct research agent.

    Frontend:
        POST /api/research/run
    """

    goal = request.goal.strip()
    conversation_id = request.conversation_id.strip()

    if not goal:
        raise HTTPException(
            status_code=400,
            detail="Research goal cannot be empty.",
        )

    if request.max_iterations is not None:
        if request.max_iterations < 1:
            raise HTTPException(
                status_code=400,
                detail="max_iterations must be at least 1.",
            )

    logger.info(
        "Received research request: '%s'",
        goal,
    )

    try:

        result_state = run_research_agent(
            user_goal=goal,
            context=context_for(goal, conversation_id),
            max_iterations=request.max_iterations or 8,
        )

        remember("short_term", conversation_id, "last_request", goal, "conversation")
        remember("short_term", conversation_id, "last_result", result_state.get("final_answer", ""), "tool_output")
        save_research_log(goal, len(result_state.get("research_steps", [])), result_state.get("final_answer", ""))

        return {
            "user_goal": result_state.get(
                "user_goal",
                goal,
            ),

            "final_answer": result_state.get(
                "final_answer",
                "",
            ),
            "query": goal,
            "summary": result_state.get("final_answer", ""),
            "key_findings": result_state.get("verified_findings", []),
            "ai_insights": result_state.get("prioritized_insights", []),
            "sources": result_state.get("source_records", []),

            "task_completed": result_state.get(
                "task_completed",
                True,
            ),

            "total_steps": len(
                result_state.get(
                    "research_steps",
                    [],
                )
            ),

            "research_steps": result_state.get(
                "research_steps",
                [],
            ),

            "observations": result_state.get(
                "observations",
                [],
            ),

            "prioritized_insights": result_state.get(
                "prioritized_insights",
                [],
            ),
            "recommendations": result_state.get("recommendations", []),

            "patent_findings": result_state.get(
                "patent_findings",
                [],
            ),

            "research_papers": result_state.get(
                "research_papers",
                [],
            ),

            "change_delta": result_state.get(
                "change_delta",
                {},
            ),
            "intent": result_state.get("intent", {}),
            "search_queries": result_state.get("search_queries", []),
            "source_records": result_state.get("source_records", []),
            "verified_findings": result_state.get("verified_findings", []),
            "retrieved_urls": result_state.get("retrieved_urls", []),
            "verification_notes": result_state.get("verification_notes", []),
            "uncertainty": result_state.get("uncertainty", {}),
            "conflicts": result_state.get("conflicts", []),
            "recovery_actions": result_state.get("recovery_actions", []),
            "conversation_id": conversation_id,
            "business_dashboard": result_state.get("business_dashboard", {}),
            "business_context": result_state.get("business_context", {}),
            "agent_pipeline": result_state.get("agent_pipeline", []),
        }

    except Exception as exc:

        logger.exception(
            "Error during research execution."
        )

        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )


# ============================================================
# STREAMING RESEARCH - SSE
# ============================================================

@app.get("/api/memory")
def get_memory(conversation_id: str = "default", scope: Optional[str] = None, limit: int = 20):
    if scope and scope not in {"short_term", "long_term"}:
        raise HTTPException(status_code=400, detail="scope must be short_term or long_term")
    return {"conversation_id": conversation_id, "memories": recall(scope, conversation_id, limit)}


@app.get("/api/research/history")
def research_history(limit: int = 20):
    return {"history": get_research_logs(limit)}


@app.post("/api/memory/long-term")
def save_long_term_memory(request: MemoryRequest):
    return remember("long_term", request.conversation_id, request.memory_key,
                    request.value, request.category)


@app.delete("/api/memory")
def delete_memory(conversation_id: str = "default", scope: Optional[str] = None,
                  memory_key: Optional[str] = None):
    if scope and scope not in {"short_term", "long_term"}:
        raise HTTPException(status_code=400, detail="scope must be short_term or long_term")
    return {"deleted": forget(conversation_id, scope, memory_key)}

@app.get("/api/research/stream")
async def stream_research(
    goal: str,
    max_iterations: int = 8,
    conversation_id: str = "default",
):
    """
    Server-Sent Events endpoint.

    Streams:

    - Goal received
    - Reasoning
    - Tool calls
    - Observations
    - Prioritized insights
    - Final answer
    - Errors
    """

    goal = goal.strip()

    if not goal:
        raise HTTPException(
            status_code=400,
            detail="Query parameter 'goal' is required.",
        )

    if max_iterations < 1:
        raise HTTPException(
            status_code=400,
            detail="max_iterations must be at least 1.",
        )

    async def event_generator():

        try:
            final_answer = ""

            for event in stream_research_agent(
                user_goal=goal,
                context=context_for(goal, conversation_id),
                max_iterations=max_iterations,
            ):

                if event.get("event") == "final_answer":
                    final_answer = event.get("final_answer", "")

                data = json.dumps(
                    event,
                    default=str,
                )

                yield f"data: {data}\n\n"

                await asyncio.sleep(0.35)

            remember("short_term", conversation_id, "last_request", goal, "conversation")
            remember("short_term", conversation_id, "last_result", final_answer, "tool_output")

        except Exception as exc:

            logger.exception(
                "SSE research stream failed."
            )

            error_event = json.dumps(
                {
                    "event": "error",
                    "message": str(exc),
                }
            )

            yield f"data: {error_event}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# ============================================================
# DATABASE - TRACKED COMPETITORS
# ============================================================

@app.get("/api/database/competitors")
def get_tracked_competitors():
    """
    Retrieve all tracked competitor entities.
    """

    try:

        competitors = get_all_tracked_competitors()

        return {
            "competitors": competitors,
            "count": len(competitors),
        }

    except Exception as exc:

        logger.exception(
            "Failed to load competitor database."
        )

        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )


# ============================================================
# CONTINUOUS MONITORING RADAR
# ============================================================

async def run_continuous_sweep():
    """
    Run autonomous monitoring sweep.
    """

    if not MONITOR_STATE["is_active"]:
        return

    MONITOR_STATE["sweep_count"] += 1

    MONITOR_STATE["last_sweep"] = datetime.now().isoformat()

    logger.info(
        "Running automated background sweep #%s...",
        MONITOR_STATE["sweep_count"],
    )

    for competitor in MONITOR_STATE["target_competitors"]:

        try:

            changes = detect_competitor_changes(
                competitor,
                {
                    "recent_announcements": [
                        "Continuous monitoring automated telemetry sweep"
                    ]
                },
            )

            if changes.get("has_changes"):

                alert = {
                    "id": (
                        f"alert-"
                        f"{len(MONITOR_STATE['recent_alerts']) + 1}"
                    ),

                    "timestamp": datetime.now().isoformat(),

                    "competitor": competitor,

                    "threat_level": "HIGH",

                    "message": (
                        f"Autonomous Radar: "
                        f"Detected operational delta for "
                        f"{competitor}. "
                        f"{changes.get('summary', '')}"
                    ),
                }

                MONITOR_STATE["recent_alerts"].insert(
                    0,
                    alert,
                )

                MONITOR_STATE["recent_alerts"] = (
                    MONITOR_STATE["recent_alerts"][:10]
                )

        except Exception as exc:

            logger.exception(
                "Monitoring failed for %s: %s",
                competitor,
                exc,
            )


# ============================================================
# START MONITORING
# ============================================================

@app.post("/api/monitor/start")
def start_continuous_monitor(
    request: MonitorRequest,
    background_tasks: BackgroundTasks,
):
    """
    Activate continuous competitor monitoring.
    """

    competitors = [
        competitor.strip()
        for competitor in request.competitors
        if competitor.strip()
    ]

    if not competitors:
        raise HTTPException(
            status_code=400,
            detail="At least one competitor is required.",
        )

    MONITOR_STATE["is_active"] = True

    MONITOR_STATE["target_competitors"] = competitors

    background_tasks.add_task(
        run_continuous_sweep
    )

    return {
        "status": "active",

        "message": (
            "Continuous monitoring radar started for: "
            + ", ".join(competitors)
        ),

        "state": MONITOR_STATE,
    }


# ============================================================
# STOP MONITORING
# ============================================================

@app.post("/api/monitor/stop")
def stop_continuous_monitor():
    """
    Stop continuous monitoring.
    """

    MONITOR_STATE["is_active"] = False

    return {
        "status": "stopped",
        "message": "Continuous monitoring radar paused.",
        "state": MONITOR_STATE,
    }


# ============================================================
# MONITORING STATUS
# ============================================================

@app.get("/api/monitor/status")
def get_monitor_status():
    """
    Return monitoring state and alerts.
    """

    return MONITOR_STATE


# ============================================================
# OPTIONAL 404 HANDLING
# ============================================================

@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    """
    Avoid unnecessary favicon 404 errors.
    """

    return Response(status_code=204)