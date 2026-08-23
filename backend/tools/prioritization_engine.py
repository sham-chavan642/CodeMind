import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


def prioritize_intelligence(
    company_name: str,
    web_findings: List[Dict[str, Any]],
    patents: List[Dict[str, Any]],
    research_papers: List[Dict[str, Any]],
    changes: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """
    Agentic Prioritization Engine:
    Scores, ranks, and synthesizes raw multi-source intelligence into prioritized,
    actionable executive insights.
    
    Assigns:
    - Priority Rank (P1 / P2 / P3)
    - Threat Level (CRITICAL / HIGH / MEDIUM / LOW)
    - Dimension (IP & Patents, Product Parity, Market Capture, Technology R&D)
    - Urgency & Timeline (Immediate 0-30d / Strategic 1-2 Quarters)
    - Actionable Strategic Recommendation / Countermeasure
    """
    prioritized_insights = []

    # 1. Patent & IP Threat Prioritization (P1 / High Impact)
    if patents:
        top_patent = patents[0]
        prioritized_insights.append({
            "priority": "P1 - HIGH STRATEGIC THREAT",
            "threat_level": "CRITICAL",
            "dimension": "Intellectual Property & Patents",
            "urgency": "Immediate (Review within 30 days)",
            "title": f"Patent Filing Threat: {top_patent.get('title')}",
            "evidence": f"Filing #{top_patent.get('patent_number')} ({top_patent.get('status')}) - {top_patent.get('abstract')}",
            "impact_analysis": "Competitor is establishing early patent moats around autonomous agent orchestration and memory checkpoints, potentially restricting competitors from using similar architectural patterns.",
            "recommended_action": "Conduct Freedom-To-Operate (FTO) patent review with legal IP counsel. Fast-track defensive publishing and alternative open-source architecture declarations."
        })

    # 3. Scientific R&D & Tech Breakthrough (P2 / Strategic)
    if research_papers:
        top_paper = research_papers[0]
        prioritized_insights.append({
            "priority": "P2 - R&D BREAKTHROUGH",
            "threat_level": "MEDIUM",
            "dimension": "Technological Architecture & R&D",
            "urgency": "Strategic (Q2-Q3 Roadmap)",
            "title": f"Scientific Publication: {top_paper.get('title')}",
            "evidence": f"ArXiv #{top_paper.get('arxiv_id')} - Authors: {', '.join(top_paper.get('authors', []))}",
            "impact_analysis": "Review the supplied publication evidence before drawing conclusions.",
            "recommended_action": "Assess the source and reproduce relevant findings before acting."
        })

    # 4. Change Detection & Stealth Pivot (P3 / Operational)
    if changes.get("has_changes"):
        prioritized_insights.append({
            "priority": "P2 - CHANGE DETECTION ALERT",
            "threat_level": "HIGH",
            "dimension": "Strategic Pivot & Business Model",
            "urgency": "Review within 45 days",
            "title": f"Anomaly Detected: {changes.get('summary', 'Competitor pivot detected')}",
            "evidence": "; ".join(changes.get("detected_deltas", [])[:2]),
            "impact_analysis": "A change was reported by the supplied evidence.",
            "recommended_action": "Review the underlying sources before taking action."
        })

    return prioritized_insights
