let eventSource = null;
let currentFinalReport = "";
let currentFullState = null;
let isMonitorActive = false;
let monitorPollInterval = null;
let timerInterval = null;
let startTime = null;

document.addEventListener("DOMContentLoaded", () => {
    initTheme();
    loadDatabaseSnapshots();
    checkHealth();
    checkMonitorStatus();
    setupKeyboardShortcuts();
    setupCommandCenter();
});

function setupCommandCenter() {
    const goalInput = document.getElementById("research-goal");
    const counter = document.getElementById("goal-counter");
    if (!goalInput || !counter) return;
    const updateCounter = () => {
        counter.textContent = `${goalInput.value.length} / 2000`;
    };
    goalInput.maxLength = 2000;
    goalInput.addEventListener("input", updateCounter);
    updateCounter();
    document.querySelectorAll(".btn").forEach(button => {
        button.addEventListener("click", event => {
            const ripple = document.createElement("span");
            ripple.className = "button-ripple";
            ripple.style.left = `${event.offsetX}px`;
            ripple.style.top = `${event.offsetY}px`;
            button.appendChild(ripple);
            setTimeout(() => ripple.remove(), 500);
        });
    });
}

/* ==========================================================================
   1. DYNAMIC THEME ENGINE
   ========================================================================== */
function initTheme() {
    const savedTheme = localStorage.getItem("agent_theme") || "cyber-midnight";
    document.documentElement.setAttribute("data-theme", savedTheme);
    const selectEl = document.getElementById("theme-select");
    if (selectEl) selectEl.value = savedTheme;
}

function changeTheme(themeName) {
    document.documentElement.setAttribute("data-theme", themeName);
    localStorage.setItem("agent_theme", themeName);
    showToast(`🎨 Theme changed to ${getThemeDisplayName(themeName)}`, "info");
}

function getThemeDisplayName(themeKey) {
    const map = {
        "cyber-midnight": "Midnight Cyber",
        "emerald-matrix": "Emerald Quantum",
        "nebula-violet": "Nebula Violet",
        "executive-light": "Clean Executive"
    };
    return map[themeKey] || themeKey;
}

/* ==========================================================================
   2. KEYBOARD SHORTCUTS & INTERACTION
   ========================================================================== */
function setupKeyboardShortcuts() {
    document.addEventListener("keydown", (e) => {
        // If typing in textarea, only allow Ctrl+Enter
        if (e.target.tagName === "TEXTAREA" || e.target.tagName === "INPUT") {
            if (e.ctrlKey && e.key === "Enter") {
                e.preventDefault();
                startResearch(true);
            }
            return;
        }

        if (e.key === "1") {
            setGoal('Research the latest developments in artificial intelligence.');
            showToast("Loaded Preset #1", "info");
        } else if (e.key === "2") {
            setGoal('Explain the latest Python release and its major changes.');
            showToast("Loaded Preset #2", "info");
        } else if (e.key === "3") {
            setGoal('Compare React and Angular for modern web development.');
            showToast("Loaded Preset #3", "info");
        }
    });
}

function showToast(message, type = "info") {
    const container = document.getElementById("toast-container");
    if (!container) return;

    const toast = document.createElement("div");
    toast.className = `toast toast-${type}`;
    const icon = type === "success" ? "✅" : (type === "error" ? "❌" : "ℹ️");
    toast.innerHTML = `<span>${icon}</span> <span>${message}</span>`;
    container.appendChild(toast);

    setTimeout(() => {
        toast.style.opacity = "0";
        toast.style.transform = "translateX(100%)";
        setTimeout(() => toast.remove(), 300);
    }, 3500);
}

/* ==========================================================================
   3. VISUAL GRAPH STATE & STATS CONTROLLER
   ========================================================================== */
function resetGraphNodes() {
    document.querySelectorAll(".graph-node").forEach(n => {
        n.classList.remove("active", "completed");
        const status = n.querySelector("b");
        if (status) status.textContent = "IDLE";
    });
    document.getElementById("graph-active-step").textContent = "Phase: Standby";
}

function setActiveGraphNode(nodeId, phaseName) {
    document.querySelectorAll(".graph-node").forEach(n => {
        const status = n.querySelector("b");
        if (n.id === nodeId) {
            n.classList.add("active");
            n.classList.remove("completed");
            if (status) status.textContent = "ACTIVE";
        } else if (n.classList.contains("active")) {
            n.classList.remove("active");
            n.classList.add("completed");
            if (status) status.textContent = "COMPLETED";
        }
    });
    if (phaseName) {
        document.getElementById("graph-active-step").textContent = `Phase: ${phaseName}`;
    }
}

function startTimer() {
    startTime = Date.now();
    const timerEl = document.getElementById("stat-timer");
    if (timerInterval) clearInterval(timerInterval);
    timerInterval = setInterval(() => {
        const elapsed = ((Date.now() - startTime) / 1000).toFixed(1);
        timerEl.textContent = `${elapsed}s`;
    }, 100);
}

function stopTimer() {
    if (timerInterval) {
        clearInterval(timerInterval);
        timerInterval = null;
    }
}

function updateThreatStat(threatLevel) {
    const threatEl = document.getElementById("stat-threat");
    if (!threatEl) return;
    threatEl.textContent = threatLevel || "NORMAL";
    threatEl.className = "stat-value";
    if (threatLevel === "CRITICAL") threatEl.classList.add("severity-critical");
    else if (threatLevel === "HIGH") threatEl.classList.add("severity-high");
    else threatEl.classList.add("severity-normal");
}

function setResearchStatus(message, state = "") {
    const statusEl = document.getElementById("research-status");
    if (!statusEl) return;
    statusEl.textContent = message;
    statusEl.className = `research-status ${state}`.trim();
}

function showResearchError(message) {
    const errorEl = document.getElementById("research-error");
    if (!errorEl) return;
    errorEl.textContent = message;
    errorEl.hidden = false;
    setResearchStatus("Research failed", "error");
}

function clearResearchError() {
    const errorEl = document.getElementById("research-error");
    if (!errorEl) return;
    errorEl.textContent = "";
    errorEl.hidden = true;
}

/* ==========================================================================
   4. HEALTH & DATABASE CONTROLS
   ========================================================================== */
function checkHealth() {
    fetch("/api/health")
        .then(res => res.json())
        .then(data => {
            const status = document.getElementById("api-status");
            status.textContent = data.status === "healthy" ? "CONNECTED" : "OFFLINE";
            status.parentElement.classList.toggle("offline", data.status !== "healthy");
        })
        .catch(err => {
            const statusEl = document.getElementById("api-status");
            statusEl.textContent = "OFFLINE";
            statusEl.parentElement.classList.add("offline");
        });
}

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>'"]/g, character => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", "\"": "&quot;"
    }[character]));
}

function sourceLink(url, label = "OPEN SOURCE") {
    if (!url || !/^https?:\/\//i.test(url)) return "";
    return `<a class="source-link" href="${escapeHTML(url)}" target="_blank" rel="noopener noreferrer">${escapeHTML(label)} ↗</a>`;
}

function confidenceBadge(confidence) {
    if (!confidence) return "";
    const normalized = String(confidence).toLowerCase();
    const label = normalized === "high" ? "HIGH CONFIDENCE" : normalized === "medium" ? "MEDIUM CONFIDENCE" : normalized.toUpperCase();
    return `<span class="source-quality quality-${normalized}">${escapeHTML(label)}</span>`;
}

function setGoal(presetGoal) {
    document.getElementById("research-goal").value = presetGoal;
    document.getElementById("research-goal").dispatchEvent(new Event("input"));
}

function switchTab(tabName) {
    document.querySelectorAll(".tab-btn").forEach(btn => btn.classList.remove("active"));
    document.querySelectorAll(".tab-content").forEach(view => view.classList.remove("active"));

    if (tabName === "trace") {
        document.getElementById("tab-trace-btn").classList.add("active");
        document.getElementById("view-trace").classList.add("active");
    } else if (tabName === "priority") {
        document.getElementById("tab-priority-btn").classList.add("active");
        document.getElementById("view-priority").classList.add("active");
    } else if (tabName === "patents") {
        document.getElementById("tab-patents-btn").classList.add("active");
        document.getElementById("view-patents").classList.add("active");
    } else if (tabName === "research") {
        document.getElementById("tab-research-btn").classList.add("active");
        document.getElementById("view-research").classList.add("active");
    } else {
        document.getElementById("tab-report-btn").classList.add("active");
        document.getElementById("view-report").classList.add("active");
    }
}

function clearConsole() {
    const timeline = document.getElementById("steps-timeline");
    timeline.innerHTML = "";
    timeline.style.display = "none";
    document.getElementById("empty-state").style.display = "flex";
    document.getElementById("step-counter").textContent = "0";

    document.getElementById("report-container").style.display = "none";
    document.getElementById("report-empty-state").style.display = "flex";
    currentFinalReport = "";
    currentFullState = null;

    document.getElementById("priority-cards").innerHTML = `<div class="matrix-empty">Analyzing intelligence to formulate prioritized action items...</div>`;
    document.getElementById("patents-cards").innerHTML = `<div class="matrix-empty">Searching patent databases...</div>`;
    document.getElementById("research-cards").innerHTML = `<div class="matrix-empty">Searching ArXiv scientific publications...</div>`;
    document.getElementById("patent-count").textContent = "0";
    document.getElementById("paper-count").textContent = "0";
    document.getElementById("priority-count").textContent = "0";
    document.getElementById("stat-steps").textContent = "0";
    document.getElementById("stat-patents").textContent = "0";
    document.getElementById("stat-papers").textContent = "0";
    updateThreatStat("NORMAL");

    resetGraphNodes();
}

function loadDatabaseSnapshots() {
    fetch("/api/database/competitors")
        .then(res => res.json())
        .then(data => {
            const listEl = document.getElementById("db-list");
            listEl.innerHTML = "";
            if (!data.competitors || data.competitors.length === 0) {
                listEl.innerHTML = `<li class="db-empty">No snapshots in database yet. Run research to save.</li>`;
                return;
            }
            data.competitors.forEach(c => {
                const li = document.createElement("li");
                li.className = "db-item";
                const dateStr = new Date(c.last_updated).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
                li.innerHTML = `<span><strong>${c.company_name}</strong></span> <span style="color:var(--text-secondary); font-size:0.7rem">${dateStr} (${c.snapshots} snapshots)</span>`;
                listEl.appendChild(li);
            });
        })
        .catch(err => console.error("Error loading db:", err));
}

/* ==========================================================================
   5. STEP CARD & INTELLIGENCE RENDERERS
   ========================================================================== */
function renderStepCard(stepNumber, thought, toolName, toolInput, observation) {
    document.getElementById("empty-state").style.display = "none";
    const timeline = document.getElementById("steps-timeline");
    timeline.style.display = "flex";

    const cardId = `step-card-${stepNumber}`;
    let card = document.getElementById(cardId);

    if (!card) {
        card = document.createElement("div");
        card.id = cardId;
        card.className = "step-card";
        timeline.appendChild(card);
        document.getElementById("step-counter").textContent = stepNumber;
        document.getElementById("stat-steps").textContent = stepNumber;
    }

    let toolBadge = toolName ? `<span class="step-tool">Tool: ${toolName}</span>` : `<span class="step-tool" style="color:var(--accent-green); border-color:rgba(16,185,129,0.3)">Status: Complete</span>`;

    let inputFormatted = toolInput ? `<div class="step-row"><span class="step-label action">Input</span><div class="step-box">${JSON.stringify(toolInput, null, 2)}</div></div>` : "";
    let obsFormatted = observation ? `<div class="step-row"><span class="step-label observe">Evidence Status</span><div class="step-box">Evidence captured from the connected source.</div></div>` : "";
    const safeStatus = toolName ? `Executing ${escapeHTML(toolName)} and collecting evidence.` : "Planning the next research action.";

    card.innerHTML = `
        <div class="step-header">
            <div>
                <span class="step-badge">Step ${stepNumber}</span>
                <span style="margin-left: 0.5rem">Autonomous ReAct Cycle</span>
            </div>
            ${toolBadge}
        </div>
        <div class="step-body">
            <div class="step-row">
                <span class="step-label reason">Execution Status</span>
                <div class="step-content">${safeStatus}</div>
            </div>
            ${inputFormatted}
            ${obsFormatted}
        </div>
    `;

    card.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

function renderPrioritizedInsights(insights) {
    const container = document.getElementById("priority-cards");
    const countEl = document.getElementById("priority-count");
    if (!insights || insights.length === 0) {
        container.innerHTML = `<div class="matrix-empty">No high-threat anomalies detected.</div>`;
        countEl.textContent = "0";
        return;
    }

    countEl.textContent = insights.length;
    container.innerHTML = "";
    let maxThreat = "NORMAL";

    insights.forEach(item => {
        const card = document.createElement("div");
        const threatClass = (item.threat_level || "").toLowerCase();
        card.className = `priority-card ${threatClass}`;
        card.setAttribute("data-search", `${item.title} ${item.dimension} ${item.recommended_action}`.toLowerCase());

        if (threatClass === "critical") maxThreat = "CRITICAL";
        else if (threatClass === "high" && maxThreat !== "CRITICAL") maxThreat = "HIGH";

        const badgeClass = threatClass === "critical" ? "badge-critical" : (threatClass === "high" ? "badge-high" : "badge-medium");

        card.innerHTML = `
            <div class="priority-header">
                <div class="priority-title">${item.title}</div>
                <span class="priority-badge ${badgeClass}">${item.priority}</span>
            </div>
            <div style="font-size:0.8rem; color:var(--text-secondary)">
                <strong>Dimension:</strong> ${item.dimension} • <strong>Urgency:</strong> ${item.urgency}
            </div>
            <p style="font-size:0.85rem; color:var(--text-primary)">${item.impact_analysis}</p>
            <div class="priority-action-box">
                <strong>⚡ Recommended Countermeasure:</strong> ${item.recommended_action}
            </div>
        `;
        container.appendChild(card);
    });

    updateThreatStat(maxThreat);
}

function renderPatents(patents) {
    const container = document.getElementById("patents-cards");
    const countEl = document.getElementById("patent-count");
    const statPatents = document.getElementById("stat-patents");
    if (!patents || patents.length === 0) {
        container.innerHTML = `<div class="matrix-empty">No patent filings found for this query.</div>`;
        countEl.textContent = "0";
        statPatents.textContent = "0";
        return;
    }

    countEl.textContent = patents.length;
    statPatents.textContent = patents.length;
    container.innerHTML = "";
    patents.forEach(p => {
        const card = document.createElement("div");
        card.className = "patent-card";
        card.setAttribute("data-search", `${p.title} ${p.patent_number} ${p.abstract}`.toLowerCase());
        card.innerHTML = `
            <div class="patent-title">${escapeHTML(p.title)}</div>
            <div class="patent-meta">
                <span>Patent #${escapeHTML(p.patent_number)}</span>
                <span>Filed: ${escapeHTML(p.filing_date)}</span>
                <span>Status: ${escapeHTML(p.status)}</span>
            </div>
            <div class="patent-abstract">${escapeHTML(p.abstract)}</div>
            <div class="moat-badge">IP Moat: ${escapeHTML(p.technological_moat)}</div>
            ${sourceLink(p.url || p.source_url)}
        `;
        container.appendChild(card);
    });
}

function renderResearchPapers(papers) {
    const container = document.getElementById("research-cards");
    const countEl = document.getElementById("paper-count");
    const statPapers = document.getElementById("stat-papers");
    if (!papers || papers.length === 0) {
        container.innerHTML = `<div class="matrix-empty">No scientific whitepapers retrieved.</div>`;
        countEl.textContent = "0";
        statPapers.textContent = "0";
        return;
    }

    countEl.textContent = papers.length;
    statPapers.textContent = papers.length;
    container.innerHTML = "";
    papers.forEach(p => {
        const card = document.createElement("div");
        card.className = "research-card";
        card.setAttribute("data-search", `${p.title} ${p.arxiv_id} ${p.summary}`.toLowerCase());
        const authors = Array.isArray(p.authors) ? p.authors.join(", ") : p.authors;
        card.innerHTML = `
            <div class="research-title">${escapeHTML(p.title)}</div>
            <div class="research-meta">
                <span>ArXiv #${escapeHTML(p.arxiv_id)}</span>
                <span>Published: ${escapeHTML(p.published)}</span>
                <span>Authors: ${escapeHTML(authors)}</span>
            </div>
            <div class="research-summary">${escapeHTML(p.summary)}</div>
            <div class="research-meta">
                Focus Area: <strong>${escapeHTML(p.impact_area || "")}</strong> ${sourceLink(p.pdf_url || p.url)}
            </div>
        `;
        container.appendChild(card);
    });
}

function renderFinalReport(markdownText) {
    currentFinalReport = markdownText;
    document.getElementById("report-empty-state").style.display = "none";
    const container = document.getElementById("report-container");
    container.style.display = "flex";

    const reportBody = document.getElementById("report-markdown");
    if (window.marked) {
        reportBody.innerHTML = marked.parse(markdownText);
    } else {
        reportBody.innerHTML = `<pre>${markdownText}</pre>`;
    }

    loadDatabaseSnapshots();
}

/* ==========================================================================
   6. REAL-TIME SEARCH FILTER
   ========================================================================== */
function filterIntelligenceCards(query) {
    const q = query.trim().toLowerCase();
    const activeTabContent = document.querySelector(".tab-content.active");
    if (!activeTabContent) return;

    const cards = activeTabContent.querySelectorAll("[data-search]");
    cards.forEach(card => {
        const text = card.getAttribute("data-search") || "";
        if (!q || text.includes(q)) {
            card.style.display = "flex";
        } else {
            card.style.display = "none";
        }
    });
}

/* ==========================================================================
   7. RESEARCH EXECUTION (STREAM & SYNC)
   ========================================================================== */
function startResearch(isStream = true) {
    const goalInput = document.getElementById("research-goal");
    const goal = goalInput.value.trim();
    if (!goal) {
        showResearchError("Enter a research objective before starting.");
        showToast("Please enter a research target or objective first!", "error");
        goalInput.focus();
        return;
    }

    clearConsole();
    clearResearchError();
    setResearchStatus(isStream ? "Connecting to live research stream..." : "Research is running...", "loading");
    switchTab("trace");
    startTimer();

    setActiveGraphNode("node-goal", "Goal Received");

    const runBtn = document.getElementById("btn-run-stream");
    const syncBtn = document.getElementById("btn-run-sync");
    runBtn.disabled = true;
    syncBtn.disabled = true;

    const finishResearch = (succeeded = true) => {
        stopTimer();
        runBtn.disabled = false;
        syncBtn.disabled = false;
        if (succeeded) {
            setResearchStatus("Research completed", "success");
            showToast("✨ Agentic Investigation Completed!", "success");
        }
    };

    if (isStream) {
        runStreamingResearch(goal, finishResearch);
    } else {
        runSyncResearch(goal, finishResearch);
    }
}

function runStreamingResearch(goal, onComplete) {
    if (eventSource) eventSource.close();

    const encodedGoal = encodeURIComponent(goal);
    eventSource = new EventSource(`/api/research/stream?goal=${encodedGoal}`);

    let activeStep = 0;
    let stepThoughts = {};
    let stepTools = {};
    let stepInputs = {};
    let streamFailed = false;

    eventSource.onmessage = (event) => {
        try {
            const data = JSON.parse(event.data);
            if (data.event === "goal_received") {
                setActiveGraphNode("node-goal", "Formulating Strategy");
            } else if (data.event === "reasoning") {
                activeStep = data.step_number;
                stepThoughts[activeStep] = data.thought;
                setActiveGraphNode("node-reason", `Step ${activeStep}: Reasoning`);
                setResearchStatus(`Reasoning through step ${activeStep}...`, "loading");
                renderStepCard(activeStep, data.thought, null, null, null);
            } else if (data.event === "tool_call") {
                stepTools[activeStep] = data.tool_name;
                stepInputs[activeStep] = data.tool_input;
                
                if (data.tool_name === "detect_competitor_changes") {
                    setActiveGraphNode("node-diff", "Analyzing Historical Diffs");
                } else {
                    setActiveGraphNode("node-tools", `Executing Tool: ${data.tool_name}`);
                }
                setResearchStatus(`Using ${data.tool_name}...`, "loading");
                
                renderStepCard(activeStep, stepThoughts[activeStep], data.tool_name, data.tool_input, null);
            } else if (data.event === "observation") {
                setActiveGraphNode("node-observe", "Capturing Telemetry");
                if (data.observation && (data.observation.status === "error" || data.observation.error)) {
                    streamFailed = true;
                    showResearchError(data.observation.error || "A research source returned an error.");
                }
                renderStepCard(activeStep, stepThoughts[activeStep], stepTools[activeStep], stepInputs[activeStep], data.observation);
            } else if (data.event === "final_answer") {
                if (streamFailed) {
                    eventSource.close();
                    onComplete(false);
                    return;
                }
                setActiveGraphNode("node-prioritize", "Prioritizing Actions");
                currentFullState = data;
                renderFinalReport(data.final_answer);
                if (data.prioritized_insights) renderPrioritizedInsights(data.prioritized_insights);
                if (data.patents) renderPatents(data.patents);
                if (data.research_papers) renderResearchPapers(data.research_papers);
                
                setTimeout(() => {
                    setActiveGraphNode("node-report", "Dossier Complete");
                }, 300);
                
                eventSource.close();
                onComplete();
            } else if (data.event === "error") {
                showResearchError(data.message || "The research stream returned an error.");
                showToast("Agent encountered error: " + data.message, "error");
                eventSource.close();
                onComplete(false);
            }
        } catch (e) {
            console.error("Error parsing stream message:", e);
        }
    };

    eventSource.onerror = (err) => {
        console.error("SSE stream error:", err);
        showResearchError("Could not connect to the research stream. Check that the FastAPI server is running.");
        eventSource.close();
        onComplete(false);
    };
}

function runSyncResearch(goal, onComplete) {
    setActiveGraphNode("node-reason", "Running ReAct Workflow");
    fetch("/api/research/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ goal: goal, max_iterations: 8 })
    })
    .then(async res => {
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || `Research request failed (${res.status}).`);
        return data;
    })
    .then(data => {
        const hasSourceError = (data.research_steps || []).some(step =>
            step.observation && (step.observation.status === "error" || step.observation.error)
        );
        if (hasSourceError) {
            const failedObservation = data.research_steps.find(step => step.observation && (step.observation.status === "error" || step.observation.error));
            showResearchError(failedObservation.observation.error || "A research source returned an error.");
            onComplete(false);
            return;
        }
        currentFullState = data;
        if (data.research_steps) {
            data.research_steps.forEach(step => {
                renderStepCard(
                    step.step_number,
                    step.thought,
                    step.tool_name,
                    step.tool_input,
                    step.observation
                );
            });
        }
        if (data.final_answer) renderFinalReport(data.final_answer);
        if (data.prioritized_insights) renderPrioritizedInsights(data.prioritized_insights);
        if (data.patent_findings) renderPatents(data.patent_findings);
        if (data.research_papers) renderResearchPapers(data.research_papers);
        setActiveGraphNode("node-report", "Dossier Complete");
        onComplete();
    })
    .catch(err => {
        showResearchError(err.message || "Network error while contacting the research API.");
        showToast("Failed to execute research: " + err, "error");
    });
}

/* ==========================================================================
   8. CONTINUOUS MONITORING RADAR
   ========================================================================== */
function toggleContinuousMonitor() {
    const btn = document.getElementById("btn-toggle-monitor");
    if (!isMonitorActive) {
        fetch("/api/monitor/start", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ competitors: [document.getElementById("research-goal").value.trim()] })
        })
        .then(res => res.json())
        .then(data => {
            isMonitorActive = true;
            btn.textContent = "Pause Radar";
            btn.style.borderColor = "var(--accent-red)";
            btn.style.color = "var(--accent-red)";
            showToast("📡 Continuous Radar Monitoring Enabled!", "success");
            startMonitorPolling();
        });
    } else {
        fetch("/api/monitor/stop", { method: "POST" })
            .then(res => res.json())
            .then(data => {
                isMonitorActive = false;
                btn.textContent = "Enable Radar";
                btn.style.borderColor = "var(--border-color)";
                btn.style.color = "var(--accent)";
                showToast("📡 Continuous Radar Paused", "info");
                stopMonitorPolling();
            });
    }
}

function checkMonitorStatus() {
    fetch("/api/monitor/status")
        .then(res => res.json())
        .then(data => {
            const btn = document.getElementById("btn-toggle-monitor");
            if (data.is_active) {
                isMonitorActive = true;
                btn.textContent = "Pause Radar";
                btn.style.borderColor = "var(--accent-red)";
                btn.style.color = "var(--accent-red)";
                renderMonitorAlerts(data.recent_alerts);
                startMonitorPolling();
            }
        });
}

function startMonitorPolling() {
    if (monitorPollInterval) clearInterval(monitorPollInterval);
    monitorPollInterval = setInterval(() => {
        fetch("/api/monitor/status")
            .then(res => res.json())
            .then(data => {
                renderMonitorAlerts(data.recent_alerts);
            });
    }, 5000);
}

function stopMonitorPolling() {
    if (monitorPollInterval) {
        clearInterval(monitorPollInterval);
        monitorPollInterval = null;
    }
}

function renderMonitorAlerts(alerts) {
    const container = document.getElementById("monitor-alerts");
    if (!alerts || alerts.length === 0) {
        container.innerHTML = `<div class="alert-empty">Radar active. Scanning competitor telemetry...</div>`;
        return;
    }
    container.innerHTML = "";
    alerts.forEach(a => {
        const div = document.createElement("div");
        div.className = "alert-item";
        div.innerHTML = `<strong>[${a.competitor}]</strong> ${a.message}`;
        container.appendChild(div);
    });
}

/* ==========================================================================
   9. EXPORT SUITE
   ========================================================================== */
function copyReport() {
    if (!currentFinalReport) {
        showToast("No dossier generated yet.", "info");
        return;
    }
    navigator.clipboard.writeText(currentFinalReport).then(() => {
        showToast("📋 Executive Dossier copied to clipboard!", "success");
    });
}

function downloadReport() {
    if (!currentFinalReport) {
        showToast("No dossier generated yet.", "info");
        return;
    }
    const blob = new Blob([currentFinalReport], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "competitor_intelligence_dossier.md";
    a.click();
    URL.revokeObjectURL(url);
    showToast("💾 Markdown dossier downloaded!", "success");
}

function exportJSON() {
    if (!currentFullState) {
        showToast("Please run research first to export JSON state.", "info");
        return;
    }
    const blob = new Blob([JSON.stringify(currentFullState, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "competitor_intelligence_state.json";
    a.click();
    URL.revokeObjectURL(url);
    showToast("📦 Full JSON state exported!", "success");
}
