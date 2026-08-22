let eventSource = null;
let currentFinalReport = "";
let currentFullState = null;
let isMonitorActive = false;
let monitorPollInterval = null;
let timerInterval = null;
let startTime = null;
const conversationId =
    localStorage.getItem("researchx_conversation_id") ||
    crypto.randomUUID();

localStorage.setItem("researchx_conversation_id", conversationId);

const suggestedQueries = [
    "Latest AI trends in 2026",
    "Best AI jobs in India",
    "Tesla vs BYD",
    "Top software companies in India"
];

document.addEventListener("DOMContentLoaded", () => {
    initTheme();
    loadDatabaseSnapshots();
    checkHealth();
    checkMonitorStatus();
    setupKeyboardShortcuts();
    setupCommandCenter();
});

/* ==========================================================================
   1. COMMAND CENTER
   ========================================================================== */

function setupCommandCenter() {
    const goalInput =
        document.getElementById("research-goal") ||
        document.getElementById("question");
    const counter = document.getElementById("goal-counter");

    const researchButton = document.getElementById("researchBtn");
    const suggestionContainer = document.getElementById("suggestedQueries");

    if (suggestionContainer) {
        suggestedQueries.forEach(query => {
            const button = document.createElement("button");
            button.type = "button";
            button.textContent = query;
            button.addEventListener("click", () => setPrompt(query));
            suggestionContainer.appendChild(button);
        });
    }

    if (researchButton) {
        researchButton.addEventListener("click", () => startResearch(false));
    }

    if (goalInput && counter) {
        const updateCounter = () => {
            counter.textContent = `${goalInput.value.length} / 2000`;
        };

        goalInput.maxLength = 2000;
        goalInput.addEventListener("input", updateCounter);
        updateCounter();
    }

    document.querySelectorAll(".btn").forEach(button => {
        button.addEventListener("click", event => {
            const ripple = document.createElement("span");
            ripple.className = "button-ripple";

            const rect = button.getBoundingClientRect();

            ripple.style.left = `${event.clientX - rect.left}px`;
            ripple.style.top = `${event.clientY - rect.top}px`;

            button.appendChild(ripple);

            setTimeout(() => {
                ripple.remove();
            }, 500);
        });
    });
}

/* ==========================================================================
   2. DYNAMIC THEME ENGINE
   ========================================================================== */

function initTheme() {
    const savedTheme =
        localStorage.getItem("agent_theme") || "cyber-midnight";

    document.documentElement.setAttribute("data-theme", savedTheme);

    const selectEl = document.getElementById("theme-select");

    if (selectEl) {
        selectEl.value = savedTheme;
    }
}

function changeTheme(themeName) {
    document.documentElement.setAttribute("data-theme", themeName);

    localStorage.setItem("agent_theme", themeName);

    showToast(
        `🎨 Theme changed to ${getThemeDisplayName(themeName)}`,
        "info"
    );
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
   3. KEYBOARD SHORTCUTS
   ========================================================================== */

function setupKeyboardShortcuts() {
    document.addEventListener("keydown", event => {
        const target = event.target;

        if (
            target &&
            (target.tagName === "TEXTAREA" ||
                target.tagName === "INPUT")
        ) {
            if (event.ctrlKey && event.key === "Enter") {
                event.preventDefault();
                startResearch(true);
            }

            return;
        }

        if (event.key === "1") {
            setGoal(
                "Research the latest developments in artificial intelligence."
            );

            showToast("Loaded Preset #1", "info");
        }

        if (event.key === "2") {
            setGoal(
                "Explain the latest Python release and its major changes."
            );

            showToast("Loaded Preset #2", "info");
        }

        if (event.key === "3") {
            setGoal(
                "Compare React and Angular for modern web development."
            );

            showToast("Loaded Preset #3", "info");
        }
    });
}

/* ==========================================================================
   4. TOAST
   ========================================================================== */

function showToast(message, type = "info") {
    const container = document.getElementById("toast-container");

    if (!container) return;

    const toast = document.createElement("div");

    toast.className = `toast toast-${type}`;

    const icon =
        type === "success"
            ? "✅"
            : type === "error"
                ? "❌"
                : "ℹ️";

    toast.innerHTML = `
        <span>${icon}</span>
        <span>${escapeHTML(message)}</span>
    `;

    container.appendChild(toast);

    setTimeout(() => {
        toast.style.opacity = "0";
        toast.style.transform = "translateX(100%)";

        setTimeout(() => {
            toast.remove();
        }, 300);
    }, 3500);
}

/* ==========================================================================
   5. GRAPH / STATS
   ========================================================================== */

function resetGraphNodes() {
    document.querySelectorAll(".graph-node").forEach(node => {
        node.classList.remove("active", "completed");

        const status = node.querySelector("b");

        if (status) {
            status.textContent = "IDLE";
        }
    });

    const activeStep = document.getElementById("graph-active-step");

    if (activeStep) {
        activeStep.textContent = "Phase: Standby";
    }
}

function setActiveGraphNode(nodeId, phaseName) {
    document.querySelectorAll(".graph-node").forEach(node => {
        const status = node.querySelector("b");

        if (node.id === nodeId) {
            node.classList.add("active");
            node.classList.remove("completed");

            if (status) {
                status.textContent = "ACTIVE";
            }
        } else if (node.classList.contains("active")) {
            node.classList.remove("active");
            node.classList.add("completed");

            if (status) {
                status.textContent = "COMPLETED";
            }
        }
    });

    const activeStep = document.getElementById("graph-active-step");

    if (activeStep && phaseName) {
        activeStep.textContent = `Phase: ${phaseName}`;
    }
}

function startTimer() {
    startTime = Date.now();

    const timerEl = document.getElementById("stat-timer");

    if (!timerEl) return;

    if (timerInterval) {
        clearInterval(timerInterval);
    }

    timerInterval = setInterval(() => {
        const elapsed =
            ((Date.now() - startTime) / 1000).toFixed(1);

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

    if (threatLevel === "CRITICAL") {
        threatEl.classList.add("severity-critical");
    } else if (threatLevel === "HIGH") {
        threatEl.classList.add("severity-high");
    } else {
        threatEl.classList.add("severity-normal");
    }
}

function checkHealth() {
    fetch("/api/health")
        .then(response => {
            if (!response.ok) {
                throw new Error(`Health check failed (${response.status}).`);
            }

            return response.json();
        })
        .then(() => {
            const status = document.getElementById("pipelineStatus");

            if (status) {
                status.textContent = "Ready";
            }
        })
        .catch(error => {
            console.error("Health check error:", error);

            const status = document.getElementById("pipelineStatus");

            if (status) {
                status.textContent = "Offline";
            }
        });
}

function setResearchStatus(message, state = "") {
    const statusEl =
        document.getElementById("research-status") ||
        document.getElementById("pipelineStatus");

    if (!statusEl) return;

    statusEl.textContent = message;
    statusEl.className = `research-status ${state}`.trim();

    const loadingSection = document.getElementById("loadingSection");

    if (loadingSection) {
        loadingSection.classList.toggle("hidden", state !== "loading");
    }
}

function showResearchError(message) {
    const errorEl = document.getElementById("research-error");

    if (errorEl) {
        errorEl.textContent = message;
        errorEl.hidden = false;
    } else {
        const resultSection = document.getElementById("resultSection");
        const summary = document.getElementById("summary");

        if (resultSection) {
            resultSection.classList.remove("hidden");
        }

        if (summary) {
            summary.textContent = message;
        }
    }

    setResearchStatus("Research failed", "error");

    const loadingSection = document.getElementById("loadingSection");

    if (loadingSection) {
        loadingSection.classList.add("hidden");
    }
}

function clearResearchError() {
    const errorEl = document.getElementById("research-error");

    if (!errorEl) return;

    errorEl.textContent = "";
    errorEl.hidden = true;
}

/* ==========================================================================
   6. SECURITY HELPERS
   ========================================================================== */

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>'"]/g, character => {
        const entities = {
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            "'": "&#39;",
            '"': "&quot;"
        };

        return entities[character];
    });
}

function sourceLink(url, label = "OPEN SOURCE") {
    if (!url || !/^https?:\/\//i.test(url)) {
        return "";
    }

    return `
        <a
            class="source-link"
            href="${escapeHTML(url)}"
            target="_blank"
            rel="noopener noreferrer"
        >
            ${escapeHTML(label)} ↗
        </a>
    `;
}

function confidenceBadge(confidence) {
    if (!confidence) return "";

    const normalized = String(confidence).toLowerCase();

    const label =
        normalized === "high"
            ? "HIGH CONFIDENCE"
            : normalized === "medium"
                ? "MEDIUM CONFIDENCE"
                : normalized.toUpperCase();

    return `
        <span class="source-quality quality-${escapeHTML(normalized)}">
            ${escapeHTML(label)}
        </span>
    `;
}

/* ==========================================================================
   7. GOAL / TABS
   ========================================================================== */

function setGoal(presetGoal) {
    const input =
        document.getElementById("research-goal") ||
        document.getElementById("question");

    if (!input) return;

    input.value = presetGoal;

    input.dispatchEvent(new Event("input"));
}

function setPrompt(prompt) {
    setGoal(prompt);
}

function switchTab(tabName) {
    document
        .querySelectorAll(".tab-btn")
        .forEach(btn => btn.classList.remove("active"));

    document
        .querySelectorAll(".tab-content")
        .forEach(view => view.classList.remove("active"));

    const tabMap = {
        trace: ["tab-trace-btn", "view-trace"],
        priority: ["tab-priority-btn", "view-priority"],
        patents: ["tab-patents-btn", "view-patents"],
        research: ["tab-research-btn", "view-research"],
        report: ["tab-report-btn", "view-report"]
    };

    const selected = tabMap[tabName] || tabMap.report;

    const button = document.getElementById(selected[0]);
    const view = document.getElementById(selected[1]);

    if (button) {
        button.classList.add("active");
    }

    if (view) {
        view.classList.add("active");
    }
}

/* ==========================================================================
   8. CLEAR CONSOLE
   ========================================================================== */

function clearConsole() {
    const timeline = document.getElementById("steps-timeline");

    if (timeline) {
        timeline.innerHTML = "";
        timeline.style.display = "none";
    }

    const emptyState = document.getElementById("empty-state");

    if (emptyState) {
        emptyState.style.display = "flex";
    }

    const stepCounter = document.getElementById("step-counter");

    if (stepCounter) {
        stepCounter.textContent = "0";
    }

    const reportContainer = document.getElementById("report-container");

    if (reportContainer) {
        reportContainer.style.display = "none";
    }

    const reportEmpty = document.getElementById("report-empty-state");

    if (reportEmpty) {
        reportEmpty.style.display = "flex";
    }

    currentFinalReport = "";
    currentFullState = null;

    const priorityCards = document.getElementById("priority-cards");

    if (priorityCards) {
        priorityCards.innerHTML = `
            <div class="matrix-empty">
                Analyzing intelligence to formulate prioritized action items...
            </div>
        `;
    }

    const patentCards = document.getElementById("patents-cards");

    if (patentCards) {
        patentCards.innerHTML = `
            <div class="matrix-empty">
                Searching patent databases...
            </div>
        `;
    }

    const researchCards = document.getElementById("research-cards");

    if (researchCards) {
        researchCards.innerHTML = `
            <div class="matrix-empty">
                Searching ArXiv scientific publications...
            </div>
        `;
    }

    [
        "patent-count",
        "paper-count",
        "priority-count",
        "stat-steps",
        "stat-patents",
        "stat-papers"
    ].forEach(id => {
        const element = document.getElementById(id);

        if (element) {
            element.textContent = "0";
        }
    });

    updateThreatStat("NORMAL");
    resetGraphNodes();
}

/* ==========================================================================
   9. DATABASE
   ========================================================================== */

function loadDatabaseSnapshots() {
    fetch("/api/database/competitors")
        .then(response => {
            if (!response.ok) {
                throw new Error("Database request failed");
            }

            return response.json();
        })
        .then(data => {
            const listEl = document.getElementById("db-list");

            if (!listEl) return;

            listEl.innerHTML = "";

            if (
                !data.competitors ||
                data.competitors.length === 0
            ) {
                listEl.innerHTML = `
                    <li class="db-empty">
                        No snapshots in database yet. Run research to save.
                    </li>
                `;

                return;
            }

            data.competitors.forEach(competitor => {
                const li = document.createElement("li");

                li.className = "db-item";

                const date = new Date(
                    competitor.last_updated
                ).toLocaleTimeString([], {
                    hour: "2-digit",
                    minute: "2-digit"
                });

                li.innerHTML = `
                    <span>
                        <strong>
                            ${escapeHTML(competitor.company_name)}
                        </strong>
                    </span>

                    <span
                        style="
                            color:var(--text-secondary);
                            font-size:0.7rem
                        "
                    >
                        ${date}
                        (${escapeHTML(competitor.snapshots)} snapshots)
                    </span>
                `;

                listEl.appendChild(li);
            });
        })
        .catch(error => {
            console.error("Error loading database:", error);
        });
}

/* ==========================================================================
   10. STEP CARD
   ========================================================================== */

function renderStepCard(
    stepNumber,
    thought,
    toolName,
    toolInput,
    observation
) {
    const emptyState = document.getElementById("empty-state");
    const timeline = document.getElementById("steps-timeline");

    if (!timeline) return;

    if (emptyState) {
        emptyState.style.display = "none";
    }

    timeline.style.display = "flex";

    const cardId = `step-card-${stepNumber}`;

    let card = document.getElementById(cardId);

    if (!card) {
        card = document.createElement("div");

        card.id = cardId;
        card.className = "step-card";

        timeline.appendChild(card);

        const stepCounter = document.getElementById("step-counter");
        const statSteps = document.getElementById("stat-steps");

        if (stepCounter) {
            stepCounter.textContent = stepNumber;
        }

        if (statSteps) {
            statSteps.textContent = stepNumber;
        }
    }

    const toolBadge = toolName
        ? `
            <span class="step-tool">
                Tool: ${escapeHTML(toolName)}
            </span>
        `
        : `
            <span
                class="step-tool"
                style="
                    color:var(--accent-green);
                    border-color:rgba(16,185,129,0.3)
                "
            >
                Status: Complete
            </span>
        `;

    const inputFormatted = toolInput
        ? `
            <div class="step-row">
                <span class="step-label action">Input</span>

                <div class="step-box">
                    ${escapeHTML(
                        JSON.stringify(toolInput, null, 2)
                    )}
                </div>
            </div>
        `
        : "";

    const obsFormatted = observation
        ? `
            <div class="step-row">
                <span class="step-label observe">
                    Evidence Status
                </span>

                <div class="step-box">
                    Evidence captured from the connected source.
                </div>
            </div>
        `
        : "";

    const safeStatus = toolName
        ? `Executing ${escapeHTML(toolName)} and collecting evidence.`
        : "Planning the next research action.";

    card.innerHTML = `
        <div class="step-header">
            <div>
                <span class="step-badge">
                    Step ${escapeHTML(stepNumber)}
                </span>

                <span style="margin-left:0.5rem">
                    Autonomous ReAct Cycle
                </span>
            </div>

            ${toolBadge}
        </div>

        <div class="step-body">
            <div class="step-row">
                <span class="step-label reason">
                    Execution Status
                </span>

                <div class="step-content">
                    ${safeStatus}
                </div>
            </div>

            ${inputFormatted}

            ${obsFormatted}
        </div>
    `;

    card.scrollIntoView({
        behavior: "smooth",
        block: "nearest"
    });
}

/* ==========================================================================
   11. PRIORITIZED INSIGHTS
   ========================================================================== */

function renderPrioritizedInsights(insights) {
    const container = document.getElementById("priority-cards");
    const countEl = document.getElementById("priority-count");

    if (!container) return;

    if (!insights || insights.length === 0) {
        container.innerHTML = `
            <div class="matrix-empty">
                No high-threat anomalies detected.
            </div>
        `;

        if (countEl) {
            countEl.textContent = "0";
        }

        return;
    }

    if (countEl) {
        countEl.textContent = insights.length;
    }

    container.innerHTML = "";

    let maxThreat = "NORMAL";

    insights.forEach(item => {
        const card = document.createElement("div");

        const threatClass = String(
            item.threat_level || ""
        ).toLowerCase();

        card.className = `priority-card ${threatClass}`;

        card.setAttribute(
            "data-search",
            `${item.title || ""} ${item.dimension || ""} ${
                item.recommended_action || ""
            }`.toLowerCase()
        );

        if (threatClass === "critical") {
            maxThreat = "CRITICAL";
        } else if (
            threatClass === "high" &&
            maxThreat !== "CRITICAL"
        ) {
            maxThreat = "HIGH";
        }

        const badgeClass =
            threatClass === "critical"
                ? "badge-critical"
                : threatClass === "high"
                    ? "badge-high"
                    : "badge-medium";

        card.innerHTML = `
            <div class="priority-header">
                <div class="priority-title">
                    ${escapeHTML(item.title)}
                </div>

                <span class="priority-badge ${badgeClass}">
                    ${escapeHTML(item.priority)}
                </span>
            </div>

            <div
                style="
                    font-size:0.8rem;
                    color:var(--text-secondary)
                "
            >
                <strong>Dimension:</strong>
                ${escapeHTML(item.dimension)}

                •

                <strong>Urgency:</strong>
                ${escapeHTML(item.urgency)}
            </div>

            <p
                style="
                    font-size:0.85rem;
                    color:var(--text-primary)
                "
            >
                ${escapeHTML(item.impact_analysis)}
            </p>

            <div class="priority-action-box">
                <strong>
                    ⚡ Recommended Countermeasure:
                </strong>

                ${escapeHTML(item.recommended_action)}
            </div>
        `;

        container.appendChild(card);
    });

    updateThreatStat(maxThreat);
}

/* ==========================================================================
   12. PATENTS
   ========================================================================== */

function renderPatents(patents) {
    const container = document.getElementById("patents-cards");
    const countEl = document.getElementById("patent-count");
    const statPatents = document.getElementById("stat-patents");

    if (!container) return;

    if (!patents || patents.length === 0) {
        container.innerHTML = `
            <div class="matrix-empty">
                No patent filings found for this query.
            </div>
        `;

        if (countEl) countEl.textContent = "0";
        if (statPatents) statPatents.textContent = "0";

        return;
    }

    if (countEl) countEl.textContent = patents.length;
    if (statPatents) statPatents.textContent = patents.length;

    container.innerHTML = "";

    patents.forEach(patent => {
        const card = document.createElement("div");

        card.className = "patent-card";

        card.setAttribute(
            "data-search",
            `${patent.title || ""} ${
                patent.patent_number || ""
            } ${patent.abstract || ""}`.toLowerCase()
        );

        card.innerHTML = `
            <div class="patent-title">
                ${escapeHTML(patent.title)}
            </div>

            <div class="patent-meta">
                <span>
                    Patent #${escapeHTML(patent.patent_number)}
                </span>

                <span>
                    Filed: ${escapeHTML(patent.filing_date)}
                </span>

                <span>
                    Status: ${escapeHTML(patent.status)}
                </span>
            </div>

            <div class="patent-abstract">
                ${escapeHTML(patent.abstract)}
            </div>

            <div class="moat-badge">
                IP Moat:
                ${escapeHTML(patent.technological_moat)}
            </div>

            ${sourceLink(
                patent.url || patent.source_url
            )}
        `;

        container.appendChild(card);
    });
}

/* ==========================================================================
   13. RESEARCH PAPERS
   ========================================================================== */

function renderResearchPapers(papers) {
    const container = document.getElementById("research-cards");
    const countEl = document.getElementById("paper-count");
    const statPapers = document.getElementById("stat-papers");

    if (!container) return;

    if (!papers || papers.length === 0) {
        container.innerHTML = `
            <div class="matrix-empty">
                No scientific whitepapers retrieved.
            </div>
        `;

        if (countEl) countEl.textContent = "0";
        if (statPapers) statPapers.textContent = "0";

        return;
    }

    if (countEl) countEl.textContent = papers.length;
    if (statPapers) statPapers.textContent = papers.length;

    container.innerHTML = "";

    papers.forEach(paper => {
        const card = document.createElement("div");

        card.className = "research-card";

        card.setAttribute(
            "data-search",
            `${paper.title || ""} ${
                paper.arxiv_id || ""
            } ${paper.summary || ""}`.toLowerCase()
        );

        const authors = Array.isArray(paper.authors)
            ? paper.authors.join(", ")
            : paper.authors || "";

        card.innerHTML = `
            <div class="research-title">
                ${escapeHTML(paper.title)}
            </div>

            <div class="research-meta">
                <span>
                    ArXiv #${escapeHTML(paper.arxiv_id)}
                </span>

                <span>
                    Published: ${escapeHTML(paper.published)}
                </span>

                <span>
                    Authors: ${escapeHTML(authors)}
                </span>
            </div>

            <div class="research-summary">
                ${escapeHTML(paper.summary)}
            </div>

            <div class="research-meta">
                Focus Area:
                <strong>
                    ${escapeHTML(paper.impact_area || "")}
                </strong>

                ${sourceLink(
                    paper.pdf_url || paper.url
                )}
            </div>
        `;

        container.appendChild(card);
    });
}

/* ==========================================================================
   14. FINAL REPORT
   ========================================================================== */

function renderFinalReport(markdownText) {
    currentFinalReport = markdownText || "";

    const emptyState =
        document.getElementById("report-empty-state");

    const container =
        document.getElementById("report-container");

    const reportBody =
        document.getElementById("report-markdown");

    if (emptyState) {
        emptyState.style.display = "none";
    }

    if (container) {
        container.style.display = "flex";
    }

    if (!reportBody) {
        const resultSection = document.getElementById("resultSection");
        const summary = document.getElementById("summary");

        if (resultSection) {
            resultSection.classList.remove("hidden");
        }

        if (summary) {
            summary.textContent = currentFinalReport;
        }

        return;
    }

    if (window.marked) {
        reportBody.innerHTML = marked.parse(
            currentFinalReport
        );
    } else {
        reportBody.innerHTML = `
            <pre>${escapeHTML(currentFinalReport)}</pre>
        `;
    }

    loadDatabaseSnapshots();
}

function renderCompactResult(data) {
    const resultSection = document.getElementById("resultSection");

    if (!resultSection) return;

    resultSection.classList.remove("hidden");

    const findings = data.key_findings || data.verified_findings || [];
    const insights = data.ai_insights || data.prioritized_insights || [];
    const sources = data.sources || data.source_records || [];
    const recommendations = data.recommendations || [];

    const findingList = document.getElementById("findings");
    const insightList = document.getElementById("insights");
    const recommendationList = document.getElementById("recommendations");
    const sourceList = document.getElementById("sources");
    const findingCount = document.getElementById("findingCount");
    const sourceCount = document.getElementById("sourceCount");

    if (findingCount) findingCount.textContent = findings.length;
    if (sourceCount) sourceCount.textContent = `${sources.length} Sources`;

    if (findingList) {
        findingList.innerHTML = findings.length
            ? findings.map(item => `<p>${escapeHTML(item.finding || item.claim || item.text || item)}</p>`).join("")
            : "<p>No verified findings returned.</p>";
    }

    if (insightList) {
        insightList.innerHTML = insights.length
            ? insights.map(item => `<p>${escapeHTML(item.insight || item.summary || item.text || item)}</p>`).join("")
            : "<p>No additional insights returned.</p>";
    }

    if (recommendationList) {
        recommendationList.innerHTML = recommendations.length
            ? recommendations.map(item => `<p>${escapeHTML(item.recommendation || item.text || item)}</p>`).join("")
            : "<p>Review the verified findings and source links.</p>";
    }

    if (sourceList) {
        sourceList.innerHTML = sources.length
            ? sources.map(source => {
                const url = source.url || source.link || "";
                return `<p>${sourceLink(url)}</p>`;
            }).join("")
            : "<p>No source records returned.</p>";
    }
}

/* ==========================================================================
   15. SEARCH FILTER
   ========================================================================== */

function filterIntelligenceCards(query) {
    const q = String(query || "")
        .trim()
        .toLowerCase();

    const activeTabContent =
        document.querySelector(".tab-content.active");

    if (!activeTabContent) return;

    const cards =
        activeTabContent.querySelectorAll("[data-search]");

    cards.forEach(card => {
        const text =
            card.getAttribute("data-search") || "";

        card.style.display =
            !q || text.includes(q)
                ? "flex"
                : "none";
    });
}

/* ==========================================================================
   16. RESEARCH EXECUTION
   ========================================================================== */

function startResearch(isStream = true) {
    const goalInput =
        document.getElementById("research-goal") ||
        document.getElementById("question");

    if (!goalInput) return;

    const goal = goalInput.value.trim();

    if (!goal) {
        showResearchError(
            "Enter a research objective before starting."
        );

        showToast(
            "Please enter a research target or objective first!",
            "error"
        );

        goalInput.focus();

        return;
    }

    if (eventSource) {
        eventSource.close();
        eventSource = null;
    }

    clearConsole();
    clearResearchError();

    setResearchStatus(
        isStream
            ? "Connecting to live research stream..."
            : "Research is running...",
        "loading"
    );

    switchTab("trace");

    startTimer();

    setActiveGraphNode(
        "node-goal",
        "Goal Received"
    );

    const runBtn =
        document.getElementById("btn-run-stream");

    const syncBtn =
        document.getElementById("btn-run-sync");

    if (runBtn) runBtn.disabled = true;
    if (syncBtn) syncBtn.disabled = true;

    const finishResearch = (succeeded = true) => {
        stopTimer();

        const loadingSection = document.getElementById("loadingSection");

        if (loadingSection) {
            loadingSection.classList.add("hidden");
        }

        if (runBtn) runBtn.disabled = false;
        if (syncBtn) syncBtn.disabled = false;

        if (succeeded) {
            setResearchStatus(
                "Research completed",
                "success"
            );

            showToast(
                "✨ Agentic Investigation Completed!",
                "success"
            );
        }
    };

    if (isStream) {
        runStreamingResearch(goal, finishResearch, conversationId);
    } else {
        runSyncResearch(goal, finishResearch);
    }
}

/* ==========================================================================
   17. STREAMING RESEARCH
   ========================================================================== */

function runStreamingResearch(goal, onComplete, activeConversationId = conversationId) {
    if (eventSource) {
        eventSource.close();
    }

    const encodedGoal =
        encodeURIComponent(goal);
    const encodedConversationId =
        encodeURIComponent(activeConversationId);

    eventSource = new EventSource(
        `/api/research/stream?goal=${encodedGoal}&conversation_id=${encodedConversationId}`
    );

    let activeStep = 0;

    const stepThoughts = {};
    const stepTools = {};
    const stepInputs = {};

    let streamFailed = false;

    eventSource.onmessage = event => {
        try {
            const data = JSON.parse(event.data);

            if (data.event === "goal_received") {
                setActiveGraphNode(
                    "node-goal",
                    "Formulating Strategy"
                );
            }

            else if (data.event === "reasoning") {
                activeStep = data.step_number;

                stepThoughts[activeStep] =
                    data.thought;

                setActiveGraphNode(
                    "node-reason",
                    `Step ${activeStep}: Reasoning`
                );

                setResearchStatus(
                    `Reasoning through step ${activeStep}...`,
                    "loading"
                );

                renderStepCard(
                    activeStep,
                    data.thought,
                    null,
                    null,
                    null
                );
            }

            else if (data.event === "tool_call") {
                stepTools[activeStep] =
                    data.tool_name;

                stepInputs[activeStep] =
                    data.tool_input;

                if (
                    data.tool_name ===
                    "detect_competitor_changes"
                ) {
                    setActiveGraphNode(
                        "node-diff",
                        "Analyzing Historical Diffs"
                    );
                } else {
                    setActiveGraphNode(
                        "node-tools",
                        `Executing Tool: ${data.tool_name}`
                    );
                }

                setResearchStatus(
                    `Using ${data.tool_name}...`,
                    "loading"
                );

                renderStepCard(
                    activeStep,
                    stepThoughts[activeStep],
                    data.tool_name,
                    data.tool_input,
                    null
                );
            }

            else if (data.event === "observation") {
                setActiveGraphNode(
                    "node-observe",
                    "Capturing Telemetry"
                );

                if (
                    data.observation &&
                    (
                        data.observation.status === "error" ||
                        data.observation.error
                    )
                ) {
                    showResearchError(
                        "One source could not be processed and was excluded."
                    );
                }

                renderStepCard(
                    activeStep,
                    stepThoughts[activeStep],
                    stepTools[activeStep],
                    stepInputs[activeStep],
                    data.observation
                );
            }

            else if (data.event === "final_answer") {
                setActiveGraphNode(
                    "node-prioritize",
                    "Prioritizing Actions"
                );

                currentFullState = data;

                renderCompactResult(data);

                renderFinalReport(
                    data.final_answer
                );

                if (data.prioritized_insights) {
                    renderPrioritizedInsights(
                        data.prioritized_insights
                    );
                }

                if (data.patents) {
                    renderPatents(data.patents);
                }

                if (data.research_papers) {
                    renderResearchPapers(
                        data.research_papers
                    );
                }

                setTimeout(() => {
                    setActiveGraphNode(
                        "node-report",
                        "Dossier Complete"
                    );
                }, 300);

                eventSource.close();
                eventSource = null;

                onComplete(true);
            }

            else if (data.event === "error") {
                showResearchError(
                    data.message ||
                    "The research stream returned an error."
                );

                showToast(
                    "Agent encountered error: " +
                    (data.message || "Unknown error"),
                    "error"
                );

                eventSource.close();
                eventSource = null;

                onComplete(false);
            }
        }

        catch (error) {
            console.error(
                "Error parsing stream message:",
                error
            );
        }
    };

    eventSource.onerror = error => {
        console.error(
            "SSE stream error:",
            error
        );

        showResearchError(
            "Could not connect to the research stream. Check that the FastAPI server is running."
        );

        eventSource.close();
        eventSource = null;

        onComplete(false);
    };
}

/* ==========================================================================
   18. SYNCHRONOUS RESEARCH
   ========================================================================== */

function runSyncResearch(goal, onComplete) {
    setActiveGraphNode(
        "node-reason",
        "Running ReAct Workflow"
    );

    fetch("/api/research/run", {
        method: "POST",

        headers: {
            "Content-Type": "application/json"
        },

        body: JSON.stringify({
            goal: goal,
            max_iterations: 8,
            conversation_id: conversationId
        })
    })

    .then(async response => {
        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                data.detail ||
                `Research request failed (${response.status}).`
            );
        }

        return data;
    })

    .then(data => {
        const failedStep =
            (data.research_steps || []).find(
                step =>
                    step.observation &&
                    (
                        step.observation.status === "error" ||
                        step.observation.error
                    )
            );

        if (failedStep) {
            showResearchError(
                "One source could not be processed and was excluded."
            );
        }

        currentFullState = data;
        renderCompactResult(data);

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

        if (data.final_answer) {
            renderFinalReport(
                data.final_answer
            );
        }

        if (data.prioritized_insights) {
            renderPrioritizedInsights(
                data.prioritized_insights
            );
        }

        if (data.patent_findings) {
            renderPatents(
                data.patent_findings
            );
        }

        if (data.patents) {
            renderPatents(
                data.patents
            );
        }

        if (data.research_papers) {
            renderResearchPapers(
                data.research_papers
            );
        }

        setActiveGraphNode(
            "node-report",
            "Dossier Complete"
        );

        onComplete(true);
    })

    .catch(error => {
        console.error(
            "Research error:",
            error
        );

        showResearchError(
            error.message ||
            "Network error while contacting the research API."
        );

        showToast(
            "Failed to execute research: " +
            error.message,
            "error"
        );

        onComplete(false);
    });
}

/* ==========================================================================
   19. CONTINUOUS MONITORING RADAR
   ========================================================================== */

function toggleContinuousMonitor() {
    const btn =
        document.getElementById(
            "btn-toggle-monitor"
        );

    if (!btn) return;

    if (!isMonitorActive) {
        const goalInput =
            document.getElementById(
                "research-goal"
            );

        const competitor =
            goalInput
                ? goalInput.value.trim()
                : "";

        if (!competitor) {
            showToast(
                "Enter a research target first.",
                "error"
            );

            return;
        }

        fetch("/api/monitor/start", {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                competitors: [competitor]
            })
        })

        .then(response => {
            if (!response.ok) {
                throw new Error(
                    "Failed to start monitor"
                );
            }

            return response.json();
        })

        .then(() => {
            isMonitorActive = true;

            btn.textContent = "Pause Radar";

            btn.style.borderColor =
                "var(--accent-red)";

            btn.style.color =
                "var(--accent-red)";

            showToast(
                "📡 Continuous Radar Monitoring Enabled!",
                "success"
            );

            startMonitorPolling();
        })

        .catch(error => {
            console.error(
                "Monitor start error:",
                error
            );

            showToast(
                "Could not start monitoring.",
                "error"
            );
        });
    }

    else {
        fetch("/api/monitor/stop", {
            method: "POST"
        })

        .then(response => {
            if (!response.ok) {
                throw new Error(
                    "Failed to stop monitor"
                );
            }

            return response.json();
        })

        .then(() => {
            isMonitorActive = false;

            btn.textContent = "Enable Radar";

            btn.style.borderColor =
                "var(--border-color)";

            btn.style.color =
                "var(--accent)";

            showToast(
                "📡 Continuous Radar Paused",
                "info"
            );

            stopMonitorPolling();
        })

        .catch(error => {
            console.error(
                "Monitor stop error:",
                error
            );
        });
    }
}

function checkMonitorStatus() {
    fetch("/api/monitor/status")
        .then(response => response.json())
        .then(data => {
            const btn =
                document.getElementById(
                    "btn-toggle-monitor"
                );

            if (!btn) return;

            if (data.is_active) {
                isMonitorActive = true;

                btn.textContent =
                    "Pause Radar";

                btn.style.borderColor =
                    "var(--accent-red)";

                btn.style.color =
                    "var(--accent-red)";

                renderMonitorAlerts(
                    data.recent_alerts
                );

                startMonitorPolling();
            }
        })
        .catch(error => {
            console.error(
                "Monitor status error:",
                error
            );
        });
}

function startMonitorPolling() {
    if (monitorPollInterval) {
        clearInterval(
            monitorPollInterval
        );
    }

    monitorPollInterval = setInterval(() => {
        fetch("/api/monitor/status")
            .then(response => response.json())
            .then(data => {
                renderMonitorAlerts(
                    data.recent_alerts
                );
            })
            .catch(error => {
                console.error(
                    "Monitor polling error:",
                    error
                );
            });
    }, 5000);
}

function stopMonitorPolling() {
    if (monitorPollInterval) {
        clearInterval(
            monitorPollInterval
        );

        monitorPollInterval = null;
    }
}

function renderMonitorAlerts(alerts) {
    const container =
        document.getElementById(
            "monitor-alerts"
        );

    if (!container) return;

    if (!alerts || alerts.length === 0) {
        container.innerHTML = `
            <div class="alert-empty">
                Radar active. Scanning competitor telemetry...
            </div>
        `;

        return;
    }

    container.innerHTML = "";

    alerts.forEach(alert => {
        const div =
            document.createElement("div");

        div.className = "alert-item";

        div.innerHTML = `
            <strong>
                [${escapeHTML(alert.competitor)}]
            </strong>

            ${escapeHTML(alert.message)}
        `;

        container.appendChild(div);
    });
}

/* ==========================================================================
   20. EXPORT SUITE
   ========================================================================== */

function copyReport() {
    if (!currentFinalReport) {
        showToast(
            "No dossier generated yet.",
            "info"
        );

        return;
    }

    navigator.clipboard
        .writeText(currentFinalReport)
        .then(() => {
            showToast(
                "📋 Executive Dossier copied to clipboard!",
                "success"
            );
        })
        .catch(error => {
            console.error(
                "Clipboard error:",
                error
            );

            showToast(
                "Could not copy report.",
                "error"
            );
        });
}

function downloadReport() {
    if (!currentFinalReport) {
        showToast(
            "No dossier generated yet.",
            "info"
        );

        return;
    }

    const blob = new Blob(
        [currentFinalReport],
        {
            type: "text/markdown"
        }
    );

    const url =
        URL.createObjectURL(blob);

    const anchor =
        document.createElement("a");

    anchor.href = url;

    anchor.download =
        "competitor_intelligence_dossier.md";

    document.body.appendChild(anchor);

    anchor.click();

    anchor.remove();

    URL.revokeObjectURL(url);

    showToast(
        "💾 Markdown dossier downloaded!",
        "success"
    );
}

function exportJSON() {
    if (!currentFullState) {
        showToast(
            "Please run research first to export JSON state.",
            "info"
        );

        return;
    }

    const blob = new Blob(
        [
            JSON.stringify(
                currentFullState,
                null,
                2
            )
        ],
        {
            type: "application/json"
        }
    );

    const url =
        URL.createObjectURL(blob);

    const anchor =
        document.createElement("a");

    anchor.href = url;

    anchor.download =
        "competitor_intelligence_state.json";

    document.body.appendChild(anchor);

    anchor.click();

    anchor.remove();

    URL.revokeObjectURL(url);

    showToast(
        "📦 Full JSON state exported!",
        "success"
    );
}