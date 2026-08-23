"""Gemini-powered structured business analysis for BizIntel AI dashboard."""

import json
import logging
import os
import re
from typing import Any, Dict, List, Optional

import requests

logger = logging.getLogger(__name__)

DEFAULT_DASHBOARD: Dict[str, Any] = {
    "opportunity_score": None,
    "decision": "INSUFFICIENT DATA",
    "score_summary": "Insufficient verified evidence to score this opportunity.",
    "competitors": [],
    "competitors_unavailable": True,
    "market_opportunity": {"labels": [], "values": [], "qualitative": True, "note": ""},
    "pricing": {"competitor_avg": None, "recommended": None, "margin_pct": None, "is_estimate": True},
    "swot": {"strength": "", "weakness": "", "opportunity": "", "threat": ""},
    "risks": [],
    "ai_insights": [],
    "recommendations": [],
    "business_summary": {},
}


def _gemini_key() -> Optional[str]:
    key = os.getenv("GEMINI_API_KEY") or os.getenv("LLM_API_KEY") or ""
    key = key.strip()
    if not key or key.startswith(("your_", "mock_")):
        return None
    return key


def _call_gemini(prompt: str, timeout: int = 35) -> Optional[str]:
    provider = os.getenv("LLM_PROVIDER", "").lower()
    if provider == "openai" or (provider not in {"gemini", "openai"} and not _gemini_key() and os.getenv("OPENAI_API_KEY")):
        key = (os.getenv("OPENAI_API_KEY") or os.getenv("LLM_API_KEY") or "").strip()
        if not key or key.startswith(("your_", "mock_")):
            return None
        try:
            endpoint = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1/responses").strip()
            model = os.getenv("OPENAI_MODEL", "gpt-5.6-luna").strip()
            if endpoint.rstrip("/").endswith("/chat/completions"):
                payload = {"model": model, "messages": [{"role": "user", "content": prompt}],
                           "temperature": 0.2, "response_format": {"type": "json_object"}}
                response = requests.post(endpoint, headers={"Authorization": f"Bearer {key}"}, json=payload, timeout=timeout)
                response.raise_for_status()
                return response.json()["choices"][0]["message"]["content"].strip()
            response = requests.post(
                endpoint,
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={"model": model, "input": prompt, "text": {"format": {"type": "json_object"}}},
                timeout=timeout,
            )
            response.raise_for_status()
            data = response.json()
            if data.get("output_text"):
                return data["output_text"].strip()
            for item in data.get("output", []):
                for content in item.get("content", []):
                    if content.get("type") in {"output_text", "text"} and content.get("text"):
                        return content["text"].strip()
            return None
        except (requests.RequestException, KeyError, IndexError, TypeError, ValueError) as exc:
            logger.warning("OpenAI business analysis failed: %s", exc)
            return None
    key = _gemini_key()
    if not key:
        return None
    try:
        response = requests.post(
            "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent",
            params={"key": key},
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"},
            },
            timeout=timeout,
        )
        response.raise_for_status()
        return response.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    except (requests.RequestException, KeyError, IndexError, TypeError, ValueError) as exc:
        logger.warning("Gemini business analysis failed: %s", exc)
        return None


def understand_business(question: str, context: str = "") -> Dict[str, Any]:
    """Agent 1: Extract structured business understanding."""
    prompt = (
        "You are a business understanding agent. Extract structured facts from the user's business idea.\n"
        "Return ONLY valid JSON with keys: business_type, location, budget, target_customer, "
        "core_question, search_location (city/area for local research).\n"
        f"Context:\n{context or 'None'}\n\nUser idea:\n{question}"
    )
    raw = _call_gemini(prompt, timeout=20)
    if raw:
        try:
            data = json.loads(raw)
            if isinstance(data, dict):
                return data
        except json.JSONDecodeError:
            pass
    loc_match = re.search(r"\bin\s+([A-Za-z\s]+?)(?:\s+with|\?|\.|$)", question, re.I)
    return {
        "business_type": question[:120],
        "location": loc_match.group(1).strip() if loc_match else "",
        "budget": "",
        "target_customer": "",
        "core_question": question,
        "search_location": loc_match.group(1).strip() if loc_match else "",
    }


def synthesize_business_dashboard(
    question: str,
    business_context: Dict[str, Any],
    findings: List[Dict[str, Any]],
    competitors: List[Dict[str, Any]],
    competitors_status: str,
) -> Dict[str, Any]:
    """Generate full dashboard payload from verified evidence via Gemini."""
    if not findings:
        dashboard = dict(DEFAULT_DASHBOARD)
        dashboard["competitors"] = competitors if competitors_status == "ok" else []
        dashboard["competitors_unavailable"] = competitors_status != "ok"
        dashboard["ai_insights"] = [
            "We couldn't retrieve enough reliable information to evaluate this business idea right now."
        ]
        dashboard["recommendations"] = [
            "Try again with a more specific business type and location.",
            "Add budget, target customer, and geographic area for sharper analysis.",
        ]
        return dashboard

    evidence = "\n".join(
        f"- [{f.get('source_title', 'Source')}]: {(f.get('evidence') or f.get('claim', ''))[:400]}"
        for f in findings[:12]
    )
    comp_text = json.dumps(competitors[:6], ensure_ascii=True) if competitors else "[]"

    prompt = (
        "You are BizIntel AI business analysis engine. Use ONLY the verified evidence and competitor data below. "
        "Never invent verified facts. Mark estimates clearly.\n\n"
        "Return ONLY valid JSON with this exact structure:\n"
        "{\n"
        '  "opportunity_score": number 0-10 or null,\n'
        '  "decision": "GO" | "VALIDATE" | "HIGH RISK" | "INSUFFICIENT DATA",\n'
        '  "score_summary": "short bullet summary like Strong market fit • Medium risk • High viability",\n'
        '  "market_opportunity": {"labels": ["Jan","Feb",...], "values": [numbers], "qualitative": bool, "note": ""},\n'
        '  "pricing": {"competitor_avg": number|null, "recommended": number|null, "margin_pct": number|null, "is_estimate": bool, "currency": "USD or INR"},\n'
        '  "swot": {"strength": "", "weakness": "", "opportunity": "", "threat": ""},\n'
        '  "risks": [{"name": "Supply Chain Risk", "level": "Low|Medium|High"}, ...],\n'
        '  "ai_insights": ["insight1", "insight2", "insight3"],\n'
        '  "recommendations": ["step1", "step2", "step3"]\n'
        "}\n\n"
        "Requirements:\n"
        "- ai_insights: 3-5 actionable insights from evidence\n"
        "- recommendations: 3-5 numbered-style action steps (without numbers in strings)\n"
        "- risks: include Supply Chain, Demand, Regulatory, Competition, Financial\n"
        "- If numerical market data unavailable, set qualitative=true and provide trend labels with estimated relative values\n"
        "- pricing numbers must be estimates if not directly in evidence; set is_estimate=true\n\n"
        f"Business idea: {question}\n"
        f"Business context: {json.dumps(business_context, ensure_ascii=True)}\n"
        f"Local competitors (Google Maps): {comp_text}\n"
        f"Verified evidence:\n{evidence}"
    )

    raw = _call_gemini(prompt)
    if not raw:
        return _fallback_dashboard(question, findings, competitors, competitors_status)

    try:
        data = json.loads(raw)
        if not isinstance(data, dict):
            return _fallback_dashboard(question, findings, competitors, competitors_status)
        data.setdefault("competitors", competitors if competitors_status == "ok" else [])
        data["competitors_unavailable"] = competitors_status != "ok"
        data["ai_insights"] = _ensure_nonempty(data.get("ai_insights"), findings, "insight")
        data["recommendations"] = _ensure_nonempty(data.get("recommendations"), findings, "recommendation")
        return data
    except json.JSONDecodeError:
        return _fallback_dashboard(question, findings, competitors, competitors_status)


def _ensure_nonempty(items: Any, findings: List[Dict], kind: str) -> List[str]:
    if isinstance(items, list) and items:
        cleaned = [str(i).strip() for i in items if str(i).strip()]
        if cleaned:
            return cleaned[:5]
    if kind == "insight":
        return [
            f"Analysis based on {len(findings)} verified source(s) from independent web research.",
            "Review competitor positioning and pricing before committing capital.",
            "Validate local demand with customer interviews in your target area.",
        ]
    return [
        "Validate demand with a small pilot or survey before full launch.",
        "Compare supplier and operating costs against your budget constraints.",
        "Monitor competitor pricing and positioning monthly.",
    ]


def _fallback_dashboard(
    question: str,
    findings: List[Dict[str, Any]],
    competitors: List[Dict[str, Any]],
    competitors_status: str,
) -> Dict[str, Any]:
    """Return only evidence-grounded fields when no LLM is available.

    Do not manufacture scores, market curves, prices, margins, or risk levels.
    The UI can still render a useful dashboard while clearly showing which
    values require additional verified data.
    """
    domains = list(dict.fromkeys(f.get("source_domain", "") for f in findings if f.get("source_domain")))
    evidence_count = len(findings)
    source_note = ", ".join(domains[:3]) or "retrieved sources"
    return {
        "opportunity_score": None,
        "decision": "INSUFFICIENT DATA",
        "score_summary": (
            f"{evidence_count} verified source(s) retrieved. "
            "A numeric opportunity score requires an LLM or additional structured market data."
        ),
        "competitors": competitors if competitors_status == "ok" else [],
        "competitors_unavailable": competitors_status != "ok",
        "market_opportunity": {
            "labels": [],
            "values": [],
            "qualitative": True,
            "note": f"No fabricated market series. Verified evidence came from {source_note}.",
        },
        "pricing": {
            "competitor_avg": None,
            "recommended": None,
            "margin_pct": None,
            "is_estimate": True,
            "currency": "INR" if "india" in question.lower() or "lakh" in question.lower() else "USD",
        },
        "swot": {
            "strength": "Verified evidence was retrieved and can be reviewed in the source list.",
            "weakness": "No model-based synthesis is available in this fallback mode.",
            "opportunity": "Use the retrieved sources to identify demand, market, and competitor signals.",
            "threat": "Unverified assumptions should not be treated as business facts.",
        },
        "risks": [],
        "ai_insights": [
            f"{evidence_count} verified source(s) are available for review.",
            "Numeric claims are intentionally omitted unless supported by retrieved evidence.",
            "Run with a configured LLM provider for structured synthesis.",
        ],
        "recommendations": [
            "Review the cited sources and validate the most decision-critical claims.",
            "Add a valid LLM API key if you want automated synthesis.",
            "Add structured competitor or pricing data before making financial decisions.",
        ],
        "business_summary": {},
    }
