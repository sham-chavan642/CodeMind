import os
import json
import asyncio
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field

from .agent import run_research_agent, stream_research_agent
from .tools.database_tool import get_all_tracked_competitors, init_database
from .tools.patents_tool import search_patents
from .tools.research_papers_tool import search_research_papers
from .tools.change_detection_tool import detect_competitor_changes

# Configure Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("competitor_agent_api")

# Initialize FastAPI App
app = FastAPI(
    title="Autonomous Research & Competitor Intelligence Agent API",
    description="Autonomous ReAct AI agent continuously gathering, analyzing, and prioritizing intelligence across Research, Patents, Competitors, and News.",
    version="2.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory Monitoring Radar State
MONITOR_STATE = {
    "is_active": False,
    "target_competitors": ["ABC", "XYZ"],
    "last_sweep": None,
    "sweep_count": 0,
    "recent_alerts": []
}


# Request & Response Models
class ResearchRequest(BaseModel):
    goal: str = Field(..., description="The user's research objective (e.g. 'Investigate competitor ABC's latest patents, research papers, and market moves.')")
    max_iterations: Optional[int] = Field(8, description="Maximum number of reasoning and tool execution iterations")


class MonitorRequest(BaseModel):
    competitors: List[str] = Field(default=["ABC", "XYZ"], description="List of competitors to monitor continuously")


class ResearchResponse(BaseModel):
    user_goal: str
    final_answer: str
    task_completed: bool
    total_steps: int
    research_steps: list
    observations: list
    prioritized_insights: Optional[list] = []
    patent_findings: Optional[list] = []
    research_papers: Optional[list] = []
    change_delta: Optional[dict] = {}


@app.on_event("startup")
def on_startup():
    """Ensure database schema is initialized on startup."""
    init_database()
    logger.info("Autonomous Intelligence Agent ready.")


@app.get("/api/health")
def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "Autonomous Research & Competitor Intelligence Agent",
        "version": "2.0.0",
        "capabilities": [
            "ReAct Agentic Reasoning Loop",
            "Multi-Source Intelligence (Patents, ArXiv Research, News, Database)",
            "Automated Threat & Action Prioritization",
            "Continuous Change Detection Engine",
            "Live SSE Event Streaming"
        ]
    }


@app.post("/api/research/run", response_model=ResearchResponse)
def execute_research(request: ResearchRequest):
    """
    Synchronously execute the multi-source ReAct reasoning loop on the user goal.
    Returns complete intelligence state, prioritized action matrix, and executive dossier.
    """
    if not request.goal.strip():
        raise HTTPException(status_code=400, detail="Research goal cannot be empty.")

    logger.info(f"Received research request: '{request.goal}'")
    try:
        result_state = run_research_agent(user_goal=request.goal, max_iterations=request.max_iterations)
        return {
            "user_goal": result_state["user_goal"],
            "final_answer": result_state["final_answer"],
            "task_completed": result_state["task_completed"],
            "total_steps": len(result_state.get("research_steps", [])),
            "research_steps": result_state.get("research_steps", []),
            "observations": result_state.get("observations", []),
            "prioritized_insights": result_state.get("prioritized_insights", []),
            "patent_findings": result_state.get("patent_findings", []),
            "research_papers": result_state.get("research_papers", []),
            "change_delta": result_state.get("change_delta", {})
        }
    except Exception as e:
        logger.error(f"Error during research execution: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/research/stream")
async def stream_research(goal: str, max_iterations: int = 8):
    """
    Server-Sent Events (SSE) endpoint to stream real-time ReAct execution:
    - Reasoning (Thoughts)
    - Actions (Tool calls across Patents, ArXiv, News, Database)
    - Observations (Tool outputs)
    - Prioritized Insights (Threat Matrix)
    - Final Answer Report
    """
    if not goal.strip():
        raise HTTPException(status_code=400, detail="Query parameter 'goal' is required.")

    async def event_generator():
        try:
            for event in stream_research_agent(user_goal=goal, max_iterations=max_iterations):
                data = json.dumps(event)
                yield f"data: {data}\n\n"
                await asyncio.sleep(0.35)
        except Exception as e:
            error_event = json.dumps({"event": "error", "message": str(e)})
            yield f"data: {error_event}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.get("/api/database/competitors")
def get_tracked_competitors():
    """Retrieve all tracked competitor entities from the historical database."""
    competitors = get_all_tracked_competitors()
    return {"competitors": competitors, "count": len(competitors)}


# -------------------------------------------------------------
# Continuous Monitoring Radar Endpoints
# -------------------------------------------------------------
async def run_continuous_sweep():
    """Simulates background autonomous monitoring sweep across tracked competitors."""
    if not MONITOR_STATE["is_active"]:
        return
        
    MONITOR_STATE["sweep_count"] += 1
    MONITOR_STATE["last_sweep"] = datetime.now().isoformat()
    logger.info(f"Running automated background sweep #{MONITOR_STATE['sweep_count']}...")

    for comp in MONITOR_STATE["target_competitors"]:
        # Run change detection
        changes = detect_competitor_changes(comp, {"recent_announcements": ["Continuous monitoring automated telemetry sweep"]})
        if changes.get("has_changes"):
            alert = {
                "id": f"alert-{len(MONITOR_STATE['recent_alerts']) + 1}",
                "timestamp": datetime.now().isoformat(),
                "competitor": comp,
                "threat_level": "HIGH",
                "message": f"Autonomous Radar: Detected operational delta for {comp}. {changes.get('summary')}"
            }
            MONITOR_STATE["recent_alerts"].insert(0, alert)
            if len(MONITOR_STATE["recent_alerts"]) > 10:
                MONITOR_STATE["recent_alerts"] = MONITOR_STATE["recent_alerts"][:10]


@app.post("/api/monitor/start")
def start_continuous_monitor(request: MonitorRequest, background_tasks: BackgroundTasks):
    """Activates background autonomous competitor radar."""
    MONITOR_STATE["is_active"] = True
    MONITOR_STATE["target_competitors"] = request.competitors
    background_tasks.add_task(run_continuous_sweep)
    return {
        "status": "active",
        "message": f"Continuous monitoring radar started for: {', '.join(request.competitors)}",
        "state": MONITOR_STATE
    }


@app.post("/api/monitor/stop")
def stop_continuous_monitor():
    """Deactivates background autonomous competitor radar."""
    MONITOR_STATE["is_active"] = False
    return {"status": "stopped", "message": "Continuous monitoring radar paused."}


@app.get("/api/monitor/status")
def get_monitor_status():
    """Returns current continuous monitoring radar status and active alerts."""
    return MONITOR_STATE


# -------------------------------------------------------------
# Static Files & Frontend Routing
# -------------------------------------------------------------
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
if os.path.exists(frontend_dir):
    app.mount("/static", StaticFiles(directory=frontend_dir), name="static")

    @app.get("/")
    def serve_frontend_root():
        return FileResponse(os.path.join(frontend_dir, "index.html"))
