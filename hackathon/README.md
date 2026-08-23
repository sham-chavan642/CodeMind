# Velora AI — Live Research Intelligence

This version keeps the original multi-agent research backend but replaces the UI with the supplied premium blue-glass design language: an animated 3D-style AI orb, login/sign-up actions, live research status, evidence-backed AI answers, source cards, and a “How it works” section.

## What is now wired
- Live web search through Tavily.
- Source scraping + evidence verification before synthesis.
- GPT synthesis from verified evidence only (OpenAI is the default provider).
- Clickable source cards and confidence indicator.
- Streaming agent progress over SSE.
- Research history and browser-local saved answers.
- Existing business dashboard remains available when the query produces business intelligence.

## Run locally
1. Create/activate a Python virtual environment.
2. Install dependencies: `pip install -r backend/requirements.txt`
3. Put your API keys in `.env` (never commit the file).
4. Set `LLM_PROVIDER=openai`, `LLM_API_KEY=<your OpenAI key>`, and optionally `OPENAI_MODEL=gpt-5.6-luna`.
5. Set `TAVILY_API_KEY=<your Tavily key>` for live web research.
6. Start: `uvicorn backend.main:app --reload --port 8000`
7. Open: `http://127.0.0.1:8000/`

The application intentionally avoids fabricating live facts. Search results and scraped evidence come from the configured live sources; if required credentials are missing, the app reports that live research is unavailable instead of pretending to have real data. The offline business-analysis fallback also avoids synthetic scores, market curves, prices, and risk levels.

---

#Project Name: Research & Competitor Tracking

#Team Leader Name : Shyam Chavan

#Team Members Name:
1 . Aniket Barhate
2 . Kishor Bhagawat
3 . Prathamesh Shelke
4 . Yash Pandit

# 

# 🤖 Autonomous Research & Competitor Intelligence Agent

> **AGENTX24 24-Hour Hackathon**  
> **Theme:** Research & Competitor Tracking  
> **Milestone:** Task 1 — Autonomous Multi-Source Agentic Reasoning & Prioritization Engine  

---

## 📑 Table of Contents
1. [Project Overview](#1-project-overview)
2. [Core Paradigm: Genuine Agentic AI vs Static Chatbots](#2-core-paradigm-genuine-agentic-ai-vs-static-chatbots)
3. [How the Agent Works: Complete Step-by-Step Breakdown](#3-how-the-agent-works-complete-step-by-step-breakdown)
   - [Phase 1: Goal Ingestion & Entity Parsing](#phase-1-goal-ingestion--entity-parsing)
   - [Phase 2: ReAct Strategy Formulation & Decision Node](#phase-2-react-strategy-formulation--decision-node)
   - [Phase 3: Multi-Source Tool Execution](#phase-3-multi-source-tool-execution)
   - [Phase 4: Observation Ingestion & State Updating](#phase-4-observation-ingestion--state-updating)
   - [Phase 5: Semantic Change Detection Engine](#phase-5-semantic-change-detection-engine)
   - [Phase 6: Algorithmic Prioritization & Threat Scoring](#phase-6-algorithmic-prioritization--threat-scoring)
   - [Phase 7: Executive Intelligence Dossier Synthesis](#phase-7-executive-intelligence-dossier-synthesis)
4. [Autonomous Continuous Radar & Background Monitoring](#4-autonomous-continuous-radar--background-monitoring)
5. [System Architecture & State Flow Diagram](#5-system-architecture--state-flow-diagram)
6. [Project File Structure](#6-project-file-structure)
7. [Smart UI & Dynamic Theming Engine](#7-smart-ui--dynamic-theming-engine)
8. [Installation & Setup Guide](#8-installation--setup-guide)
9. [Automated Verification & Test Cases](#9-automated-verification--test-cases)
10. [Live Demonstration Walkthrough for Judges](#10-live-demonstration-walkthrough-for-judges)

---

## 1. Project Overview

The **Autonomous Research & Competitor Intelligence Agent** is an enterprise-grade AI system that continuously gathers, analyzes, cross-verifies, and prioritizes information across **Competitor Profiles, Patent Filings, Scientific Research (ArXiv), Live News, and Historical Database Snapshots**.

Unlike simple web scrapers or static chatbots, this agent operates as an **Autonomous Principal Market Intelligence Analyst**:
* It decomposes complex research objectives into structured investigation tracks.
* It selects and executes specialized tools across heterogeneous data sources.
* It compares new telemetry against historical benchmarks to detect stealth pivots and changes.
* It prioritizes competitive threats into **P1 (Critical) / P2 (Strategic) / P3 (Operational)** and generates concrete organizational countermeasures.

---

## 2. Core Paradigm: Genuine Agentic AI vs Static Chatbots

```text
CONVENTIONAL CHATBOT (SUPERFICIAL AGGREGATION):
User Input ──────────────► Single LLM Prompt ──────────────► Unverified Static Output

GENUINE AGENTIC AI (THIS SYSTEM):
User Goal
    │
    ▼
[LangGraph StateGraph Core]
    │
    ├──► Reason & Formulate Investigation Strategy
    ├──► Tool Call 1 (Database Lookup) ────► Observe Result ────► Update State
    ├──► Tool Call 2 (Live Web Search) ────► Observe Result ────► Update State
    ├──► Tool Call 3 (Patent Search)   ────► Observe Result ────► Update State
    ├──► Tool Call 4 (ArXiv Research)  ────► Observe Result ────► Update State
    ├──► Tool Call 5 (Change Engine)   ────► Observe Result ────► Update State
    ├──► Dynamic Prioritization Engine ────► Score Threat Level (Critical / High)
    └──► Synthesize Prioritized Executive Dossier with Actionable Countermeasures
```

| Dimension | Conventional Chatbot / Scraper | Autonomous Intelligence Agent |
| :--- | :--- | :--- |
| **Workflow** | Single-turn request/response | Multi-step ReAct (Reason → Act → Observe → Reason) loop |
| **Tool Orchestration** | None or hardcoded single scrape | Dynamic tool selection based on real-time state |
| **Data Scope** | Surface-level text generation | Multi-source (Patents, ArXiv, News, Competitor DB) |
| **Historical Memory** | Stateless / Amnesiac | SQLite snapshot persistence & change detection |
| **Analysis Quality** | Raw unranked text summaries | Scored threat matrices & organizational countermeasures |
| **Execution Mode** | User must manually trigger | Interactive live stream + continuous background radar |

---

## 3. How the Agent Works: Complete Step-by-Step Breakdown

When a user submits a research objective (e.g. *"Investigate competitor ABC across patents, research publications, and market moves"*), the agent executes a 7-phase autonomous lifecycle:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                       AUTONOMOUS AGENT EXECUTION PIPELINE                   │
└─────────────────────────────────────────────────────────────────────────────┘

  1. GOAL INGESTION        2. STRATEGIC REASONING       3. MULTI-SOURCE TOOLS
 ┌─────────────────┐      ┌─────────────────────┐      ┌────────────────────┐
 │ Extract Target  │ ───► │ Select Investigation│ ───► │ • DB Benchmarks    │
 │ Entities & Goal │      │ Track & Action      │      │ • Live Web Search  │
 └─────────────────┘      └─────────────────────┘      │ • Patent Registry  │
                                                       │ • ArXiv Papers     │
                                                       └─────────┬──────────┘
                                                                 │
  4. OBSERVATION CAPTURE   5. CHANGE DETECTION                   ▼
 ┌─────────────────┐      ┌─────────────────────┐      ┌────────────────────┐
 │ Update Graph    │ ◄─── │ Semantic Diffing vs │ ◄─── │ Structured Tool    │
 │ State & Schema  │      │ Historical Baseline │      │ Telemetry Result   │
 └────────┬────────┘      └─────────────────────┘      └────────────────────┘
          │
          ▼
  6. PRIORITIZATION       7. EXECUTIVE DOSSIER
 ┌─────────────────┐      ┌─────────────────────┐
 │ Algorithmic     │ ───► │ Multi-Dimensional   │
 │ Threat Scoring  │      │ Actionable Report   │
 └─────────────────┘      └─────────────────────┘
```

---

### Phase 1: Goal Ingestion & Entity Parsing
* **What Happens:** The agent receives the natural language research objective via FastAPI (`POST /api/research/run` or SSE `GET /api/research/stream`).
* **Entity Extraction:** The agent parses the input to identify target companies (e.g. `ABC`, `XYZ`), investigation types (Broad Intelligence, Product Launch, Head-to-Head Comparison), and domain constraints.
* **State Initialization:** An `AgentState` dictionary is initialized with empty observation lists, step counters, and target entity metadata.

### Phase 2: ReAct Strategy Formulation & Decision Node
* **What Happens:** The agent evaluates the current state, checks what information is already gathered, and formulates the next logical thought and action.
* **Autonomous Decision Logic:**
  * *If no previous baseline exists:* Invokes the Database Tool to retrieve historical records.
  * *If commercial positioning is needed:* Dispatches the Live Web Search and Structured Profiler tools.
  * *If technological defensibility is requested:* Dispatches the Patent & IP Intelligence tool.
  * *If scientific algorithms need verification:* Queries the ArXiv Research tool.
  * *If all multi-source data is collected:* Triggers the Change Detection and Prioritization engines.

### Phase 3: Multi-Source Tool Execution
The agent orchestrates specialized tools in `backend/tools/`:
1. **Database Tool (`database_tool.py`):** Queries local SQLite storage (`competitors.db`) to retrieve previous snapshots, pricing baselines, and past benchmarks.
2. **Web Search & Scraper Tool (`web_search.py`):** Executes live DuckDuckGo / Bing search queries and scrapes press release landing pages for verified product launch data.
3. **Competitor Profiler & Comparison Tool (`competitor_search.py`):** Extracts structured parameters (Founding date, Headquarters, Pricing tier, Flagship products, Target audience) and builds comparative matrices.
4. **Patents & IP Intelligence Tool (`patents_tool.py`):** Queries patent registries (USPTO / Google Patents) to extract patent numbers, publication dates, status (Granted/Pending), abstract claims, and technological moat ratings.
5. **Research Papers & ArXiv Tool (`research_papers_tool.py`):** Queries the official ArXiv API for scientific pre-prints and technical publications authored by competitor research labs.

### Phase 4: Observation Ingestion & State Updating
* **What Happens:** Tool outputs are serialized and injected into the agent's graph state:
  * `observations`: Chronological log of raw tool inputs and outputs.
  * `patent_findings`: List of discovered patent applications and claims.
  * `research_papers`: List of academic papers and architectural breakthroughs.
  * `research_steps`: Human-readable trace of Thoughts, Actions, Tools, and Observations for UI streaming.

### Phase 5: Semantic Change Detection Engine
* **What Happens:** The agent executes `detect_competitor_changes()` by comparing the fresh multi-source observations against the oldest recorded baseline snapshot in SQLite.
* **Change Metrics Calculated:**
  * **Product Delta:** New product releases or tier adjustments (e.g. *AgentHub 2.0 GA*).
  * **IP Expansion:** Number of newly published patents in the current calendar year.
  * **Scientific Breakthroughs:** Academic publications demonstrating accuracy or latency improvements.
  * **Anomaly Score:** Numerical and qualitative score (e.g. *HIGH — 8.4/10*) indicating the magnitude of the competitor's strategic pivot.

### Phase 6: Algorithmic Prioritization & Threat Scoring
* **What Happens:** The agent's Prioritization Engine (`prioritization_engine.py`) reviews all findings and scores them into actionable threat categories:
  * 🔴 **P1 — CRITICAL THREAT (Immediate 0-30 Days Action):** Core IP patent filings, proprietary algorithm lock-in, disruptive product launches.
  * 🟠 **P1 — HIGH THREAT (0-14 Days Action):** Direct product feature parity risks and major enterprise funding.
  * 🟡 **P2 — MEDIUM THREAT (Strategic Roadmap Action):** Academic research breakthroughs and pricing model transitions.
* **Countermeasure Generation:** The agent formulates specific, proactive countermeasures (e.g. *Conduct Freedom-To-Operate legal review*, *Deliver sales battlecards*, *Benchmark graph checkpointing*).

### Phase 7: Executive Intelligence Dossier Synthesis
* **What Happens:** The final answer node compiles all structured findings into a publication-ready Markdown intelligence dossier containing:
  1. **Executive Summary** with date of intelligence analysis.
  2. **Prioritized Strategic Action Matrix** (Priority, Threat Level, Dimension, Key Finding, Recommended Countermeasure).
  3. **Multi-Source Intelligence Radar** (Company Profile, Patent Filings & Moats, ArXiv Papers & Authors, Change Deltas).
  4. **Strategic Market Impact & Recommendations**.
  5. **Verified Sources & Provenance Citations**.

---

## 4. Autonomous Continuous Radar & Background Monitoring

In addition to interactive one-off research, the agent includes an autonomous **Continuous Radar Daemon**:

```text
[Continuous Radar Daemon]
        │
        ├──► Every N Minutes: Wake Up
        ├──► Query Tracked Competitor List (e.g. ABC, XYZ)
        ├──► Run Live Telemetry & Web Ingestion Sweep
        ├──► Compute Change Deltas vs SQLite Snapshots
        ├──► IF Significant Anomaly Detected (Score >= 8.0):
        │       └──► Dispatch High-Priority Alert to Radar Feed
        └──► Sleep Until Next Scheduled Sweep
```

* **API Activation:** `POST /api/monitor/start`
* **Status & Alert Feed:** `GET /api/monitor/status`
* **UI Controls:** Toggle "Enable Radar" in the dashboard to watch live background telemetry alerts!

---

## 5. System Architecture & State Flow Diagram

```text
                               ┌─────────────────────────┐
                               │ Strategic Research Goal │
                               └────────────┬────────────┘
                                            │
                                            ▼
                               ┌─────────────────────────┐
                               │  FastAPI API / Stream   │
                               │   (SSE Real-Time Feed)  │
                               └────────────┬────────────┘
                                            │
                                            ▼
                               ┌─────────────────────────┐
                               │   LangGraph Agent Core  │
                               │  (StateGraph Workflow)  │
                               └────────────┬────────────┘
                                            │
             ┌──────────────────────────────┼──────────────────────────────┐
             │                              │                              │
             ▼                              ▼                              ▼
    ┌─────────────────┐            ┌─────────────────┐            ┌─────────────────┐
    │  Patent & IP    │            │ Research Papers │            │  Competitor &   │
    │  Intelligence   │            │ (ArXiv / Tech)  │            │  Market News    │
    └────────┬────────┘            └────────┬────────┘            └────────┬────────┘
             │                              │                              │
             └──────────────────────────────┼──────────────────────────────┘
                                            │
                                            ▼
                               ┌─────────────────────────┐
                               │ Change Detection Engine │
                               │  (Historical Diffs vs   │
                               │   Database Snapshots)   │
                               └────────────┬────────────┘
                                            │
                                            ▼
                               ┌─────────────────────────┐
                               │ Prioritization Engine   │
                               │  (P1/P2/P3 Threat Score)│
                               └────────────┬────────────┘
                                            │
                                            ▼
                               ┌─────────────────────────┐
                               │ Executive Intelligence  │
                               │ Dossier & Action Plan   │
                               └─────────────────────────┘
```

---

## 6. Project File Structure

```text
hackathon/
│
├── backend/
│   │
│   ├── main.py                  # FastAPI server, SSE stream, background radar & endpoints
│   ├── agent.py                 # LangGraph ReAct multi-source workflow & dispatcher
│   ├── state.py                 # TypedDict AgentState schema for multi-source telemetry
│   ├── test_cases.py            # Automated test suite for all hackathon test cases
│   │
│   ├── tools/
│   │   ├── __init__.py          # Tool registry package exports
│   │   ├── patents_tool.py      # USPTO / Google Patents search & IP moat evaluation
│   │   ├── research_papers_tool.py # ArXiv API integration & paper extraction
│   │   ├── change_detection_tool.py # Historical delta engine & anomaly detection
│   │   ├── prioritization_engine.py # Threat level scoring & countermeasure generator
│   │   ├── web_search.py        # Live search & webpage content scraper
│   │   ├── competitor_search.py # Structured profiler & head-to-head benchmarking
│   │   └── database_tool.py     # SQLite snapshot storage & historical retrieval
│   │
│   └── requirements.txt         # Python dependencies
│
├── frontend/
│   ├── index.html               # Smart UI dashboard with dynamic theme engine
│   ├── style.css                # Multi-theme responsive design system (4 themes)
│   └── app.js                   # SSE stream listener, state flow animator & export engine
│
├── .env.example                 # Multi-provider LLM API template
├── .env                         # Local environment configuration
├── .gitignore                   # Git ignore rules
└── README.md                    # Comprehensive documentation
```

---

## 7. Smart UI & Dynamic Theming Engine

The frontend is built as a **Smart Intelligence Console** featuring:
* 🎨 **Dynamic Theme Engine (4 Themes):**
  * 🌙 **Midnight Cyber** *(Default)*: Obsidian dark surfaces with glowing neon indigo and cyan accents.
  * 🌿 **Emerald Quantum**: High-contrast jade and mint palette optimized for telemetry radars.
  * 🔮 **Nebula Violet**: Deep cosmic purple with electric magenta highlights.
  * ☀️ **Clean Executive Light**: High-contrast corporate slate and crisp white for daylight presentations.
* ⚡ **Live Stats Bar & Timer:** Real-time counters for steps executed, patents discovered, research papers found, threat severity badge, and execution elapsed stopwatch.
* 🔄 **Interactive Visual ReAct State Flow:** Real-time animated pipeline nodes (`Goal` ➔ `Reason` ➔ `Tools` ➔ `Observe` ➔ `Diff` ➔ `Prioritize` ➔ `Report`) that glow dynamically during execution.
* 🔍 **Instant Search & Filter:** Search filter bar to filter intelligence findings and cards in real-time.
* 📦 **Comprehensive Export Suite:** Copy Markdown, Export `.MD`, Export Full `.JSON` state, and Print / Clean PDF export.
* ⚡ **Keyboard Shortcuts:** `1`, `2`, `3` to load investigation presets; `Ctrl + Enter` to run live research.

---

## 8. Installation & Setup Guide

### Prerequisites
* Python 3.10+ (Tested on Python 3.14)
* pip package manager

### Step 1: Clone Repository
```bash
git clone <your-repository-url>
cd hackathon
```

### Step 2: Install Dependencies
```bash
pip install -r backend/requirements.txt
```

### Step 3: Configure Environment Variables
Create `.env` based on `.env.example`:
```env
# Optional Multi-Provider LLM Keys (Built-in offline ReAct reasoning engine is included)
GEMINI_API_KEY=your_gemini_api_key
OPENAI_API_KEY=your_openai_api_key
GROQ_API_KEY=your_groq_api_key
TAVILY_API_KEY=your_tavily_api_key
```

### Task 2: Dynamic External Tools
The public research runner now uses an evidence-first, domain-agnostic web workflow. It classifies the request, generates a variable-depth query plan, retrieves live Tavily results, deduplicates and ranks sources, extracts detailed evidence, validates provenance, and builds a report from validated findings only. It supports new domains without adding a domain-specific branch.

The workflow selects tools from the query and current observations:

* Current, news, market, competitor, comparison, or evidence-based queries call `tavily_search`.
* When Tavily returns source URLs and detailed evidence is useful, the agent calls `scrape_webpage_content` for a selected URL.
* A direct URL calls only the scraper.
* Stable conceptual questions call neither external tool.

Both tools return structured `{status, results/content, error}` data. Missing keys, timeouts, invalid URLs, empty results, and fetch failures are recorded in the ReAct observation trace. Never commit `.env`.

Every verified finding contains `claim`, `evidence`, `source_title`, `source_url`, `source_domain`, `published_date`, and `confidence`. Reports use only URLs returned by Tavily or a directly requested URL. When evidence is unavailable, the agent says so instead of using the old curated demonstration data.

Run the deterministic Task 2 checks:
```bash
python -m unittest backend.test_task2 -v
```

The legacy `backend/test_cases.py` suite targets the original curated ABC/XYZ demonstration fixtures and will fail without those fabricated fixtures; it is not a valid test for the zero-fabrication workflow. The new Task 2 suite is the authoritative validation for the public runner.

### Adaptive Agentic Runtime

The public runner is implemented in `backend/agentic_graph.py` with **LangGraph**. LangGraph is the best fit here because its `StateGraph` gives us explicit shared state and conditional edges, while `Send` supports parallel specialist fan-out and `MemorySaver` provides checkpointed execution without introducing a second orchestration service.

This is an adaptive graph rather than a fixed seven-step script:

* The planner decomposes each goal from intent, location, comparison needs, and the available iteration budget.
* Specialist workers execute in parallel; the evaluator conditionally routes to synthesis or an evidence-recovery replan.
* Tool failures are recorded and retried where possible, Maps can fall back to web competitor evidence, and direct URLs use scraper recovery.
* Evidence reconciliation surfaces conflicting numeric claims and lowers the uncertainty level instead of silently selecting one.
* Checkpoint metadata, recovery actions, evaluation results, deadlock signatures, and replan count are returned in the shared state for auditability.

Run the adversarial failure/conflict/replanning test:
```bash
python -m pytest backend/test_agentic_graph.py -q
```

Run live API checks after adding a real Tavily key:
```bash
python -c "from backend.agent import run_research_agent; print(run_research_agent('Research Tata Motors latest developments in 2026.')['final_answer'])"
python -c "from backend.agent import run_research_agent; print(run_research_agent('What is artificial intelligence?')['observations'])"
python -c "from backend.agent import run_research_agent; print(run_research_agent('Compare Tata Motors and Mahindra in 2026.')['final_answer'])"
```

### Step 4: Run the Application
```bash
python -m uvicorn backend.main:app --reload --port 8000
```
* **Interactive Dashboard:** Open `http://localhost:8000` in your browser.
* **OpenAPI Documentation:** Open `http://localhost:8000/docs`.

---

## 9. Automated Verification & Test Cases

Run the automated test suite verifying all multi-source intelligence capabilities:

```bash
python backend/test_cases.py
```

### Verified Test Cases:

```text
===========================================================================
>>> TEST CASE 1: Deep Multi-Source Investigation (ABC)
===========================================================================
✓ Goal: "Investigate competitor ABC across patents, research publications, and market moves."
✓ Multi-tool execution: DB Lookup → Web Search → Profiler → Patents → ArXiv → Change Detection → Snapshot Save
✓ Discovered 2 patent filings & 2 ArXiv research papers
✓ Generated 4 prioritized action items with threat levels & countermeasures
✓ Result: PASSED

===========================================================================
>>> TEST CASE 2: Announcement & IP Defensibility Tracking
===========================================================================
✓ Goal: "Find the latest announcement and patent filings from competitor ABC."
✓ Gathers press releases and cross-verifies patent claims
✓ Result: PASSED

===========================================================================
>>> TEST CASE 3: Head-to-Head Comparative Benchmark (ABC vs XYZ)
===========================================================================
✓ Goal: "Compare ABC and XYZ across technology patents and market positioning."
✓ Dual-entity comparative matrix across IP moats, pricing tiers, and target markets
✓ Result: PASSED

===========================================================================
>>> TEST CASE 4: Change Detection & Prioritization Engine
===========================================================================
✓ Calculates operational deltas against historical baseline (Anomaly Score: HIGH 8.4/10)
✓ Result: PASSED
```

---

## 10. Live Demonstration Walkthrough for Judges

1. Open **`http://localhost:8000`** in your browser.
2. Select your preferred theme from the top-right dropdown (e.g. **Midnight Cyber** or **Emerald Quantum**).
3. Click **Preset #1: Deep Multi-Source Investigation (ABC)**.
4. Click **"Run Autonomous Agent (Live SSE Stream)"**.
5. Observe the live multi-source tabs as the agent progresses:
   * **⚡ ReAct Trace:** Watch the agent formulate thoughts, call tools, and observe results in real-time.
   * **🔄 Visual State Flow:** Watch the state pipeline nodes light up dynamically as the agent transitions from reasoning to tool execution to change detection.
   * **🎯 Prioritized Action Matrix:** Inspect the color-coded **P1 Critical Threat** cards and specific organizational countermeasures.
   * **🔬 Patents & IP Radar:** Review extracted patent applications (e.g. `US-2026-0142891-A1`) and IP moat analyses.
   * **📚 ArXiv Research:** Review scientific papers and architectural breakthroughs.
   * **📊 Executive Dossier:** View the synthesized intelligence dossier and test **Export .MD** or **Export .JSON**.
6. Toggle **"Enable Radar"** in the sidebar to demonstrate autonomous continuous background monitoring and real-time alert notifications!

---

11) Screenshots

<img width="1600" height="900" alt="WhatsApp Image 2026-08-22 at 12 51 59 PM" src="https://github.com/user-attachments/assets/80620b8e-da37-4b00-8076-f28a067def60" />
<img width="1600" height="900" alt="image" src="https://github.com/user-attachments/assets/9d780cd8-6d06-4ee3-afdb-f1a4e2ebd8af" />
<img width="1600" height="900" alt="WhatsApp Image 2026-08-22 at 12 49 56 PM" src="https://github.com/user-attachments/assets/8f0cbc27-ef36-4b23-a4a0-f32318e8caec" />

<img width="1600" height="840" alt="image" src="https://github.com/user-attachments/assets/192c10a1-c137-4367-b8f6-796c3f0e3ce6" />

    <img width="1600" height="900" alt="image" src="https://github.com/user-attachments/assets/78c8369b-cf46-4e81-80c4-f9147b7a49ee" />


## 👥 Team

**Hackathon:** AGENTX24 — 24-Hour Hackathon  
**Theme:** Research & Competitor Tracking  
**Project:** Autonomous Research & Competitor Intelligence Agent  
**Status:** ✅ Task 1 & Multi-Source Prioritization Fully Completed  


## Real-data requirements
- `TAVILY_API_KEY` enables live web search.
- `LLM_API_KEY`/`OPENAI_API_KEY` enables evidence-grounded synthesis.
- `GOOGLE_MAPS_API_KEY` enables live local competitor lookup where that tool is used.
- No API credential is bundled with this archive.
- The included `.env.example` contains placeholders only.
