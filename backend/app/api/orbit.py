import re
import time
from typing import Any, Dict, List, Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from app.services import orbit_store
from app.services import threat_detector, security_auditor

router = APIRouter(prefix="/orbit", tags=["orbit"])


class PMChatRequest(BaseModel):
    message: str


class PMChatResponse(BaseModel):
    reply: str


class ChatMessage(BaseModel):
    author: str
    text: str
    created_at: str


class PulseState(BaseModel):
    value: str
    color: str


class AgentCard(BaseModel):
    initials: str
    role: str
    name: str
    statusClass: str
    caption: str
    status: str
    recent: List[str]


class WorkflowItem(BaseModel):
    item: str
    owner: str
    status: str


class WeeklyPulse(BaseModel):
    date: str
    duration: str
    shield: str
    agenda: List[str]


class OrbitSnapshotResponse(BaseModel):
    pulse: PulseState
    agents: List[AgentCard]
    workflow: List[WorkflowItem]
    weeklyPulse: WeeklyPulse
    chatHistory: List[ChatMessage]
    agentHistories: Dict[str, List[ChatMessage]]


class AgentChatRequest(BaseModel):
    agent_code: str
    message: str


class AgentChatResponse(BaseModel):
    reply: str
    agent_code: str


_VALID_AGENT_CODES = {"PA", "PM", "FC", "CY"}
_CHAT_RATE_LIMIT_WINDOW_S = 60
_CHAT_RATE_LIMIT_MAX_REQUESTS = 15
_chat_rate_limit_state: Dict[str, List[float]] = {}


def _sanitize_message(message: str) -> str:
    # Strip control chars and cap length to reduce abuse surface.
    cleaned = re.sub(r"[\x00-\x1f\x7f]", " ", message).strip()
    if len(cleaned) > 400:
        cleaned = cleaned[:400]
    return cleaned


def _enforce_rate_limit(client_ip: str) -> None:
    now = time.time()
    hits = _chat_rate_limit_state.get(client_ip, [])
    hits = [h for h in hits if now - h <= _CHAT_RATE_LIMIT_WINDOW_S]
    if len(hits) >= _CHAT_RATE_LIMIT_MAX_REQUESTS:
        raise HTTPException(status_code=429, detail="Rate limit exceeded for chat endpoint")
    hits.append(now)
    _chat_rate_limit_state[client_ip] = hits


def _build_pa_reply(question: str) -> str:
    normalized = question.strip().lower()
    if "approv" in normalized:
        return (
            "Approval queue checked. All pending items have been surfaced to the one-click review panel. "
            "No escalations required at this time."
        )
    if "schedul" in normalized or "meeting" in normalized or "calendar" in normalized:
        return (
            "Schedule reviewed. No conflicts in the next 72 hours. "
            "Weekly Pulse session is confirmed for the standard slot."
        )
    if "escalat" in normalized or "urgent" in normalized:
        return (
            "Escalation received. Routing to relevant agent with Level Orange priority flag. "
            "You will receive a follow-up once the owner confirms receipt."
        )
    if "status" in normalized or "update" in normalized:
        return (
            "All agents reporting on-schedule. PM gate is active, Finance and Cyber checks in progress. "
            "No blocked items in the PA queue."
        )
    return (
        "PA acknowledged. Intent captured and queued for structured action. "
        "I will confirm owner, timing, and completion criteria before proceeding."
    )


def _build_fc_reply(question: str) -> str:
    normalized = question.strip().lower()
    if "ledger" in normalized or "audit" in normalized:
        return (
            "Ledger review complete. No anomalies detected in the current cycle. "
            "Audit evidence bundle is current and archived."
        )
    if "capital" in normalized or "call" in normalized:
        return (
            "Capital call reviewed. Subscription agreement is in the document pack. "
            "Awaiting final rights verification before moving to execution stage."
        )
    if "compliance" in normalized or "legal" in normalized:
        return (
            "Compliance posture is stable. All active agreements are within review window. "
            "No outstanding legal flags on the current transfer queue."
        )
    if "status" in normalized or "update" in normalized:
        return (
            "Finance status: no anomalies, audit bundle exported, capital call queue clear. "
            "All rights packets confirmed for active transactions."
        )
    return (
        "Finance desk received. Item queued for rights review and ledger treatment verification "
        "before any capital movement is authorized."
    )


def _build_cy_reply(question: str) -> str:
    normalized = question.strip().lower()
    if "breach" in normalized or "leak" in normalized or "expos" in normalized:
        return (
            "No active breach indicators. Latest credential scan returned clean. "
            "Exposure posture is within acceptable thresholds."
        )
    if "mfa" in normalized or "2fa" in normalized or "key" in normalized:
        return (
            "MFA posture confirmed. Hardware-key control validated across all primary account workflows. "
            "No deviations in the approval path."
        )
    if "monitor" in normalized or "alert" in normalized:
        return (
            "Monitoring is active at standard sensitivity. Suspicious transfer pattern rules are current. "
            "Shield score trend is stable."
        )
    if "status" in normalized or "update" in normalized:
        return (
            "Cyber status: no threats, MFA enforced, monitoring active. "
            "Shield score is Green. No escalations pending."
        )
    return (
        "Cyber desk received. Running targeted scan on the concern area. "
        "Results will be surfaced with risk severity and recommended mitigation."
    )


async def _build_cy_threat_aware_reply(question: str) -> str:
    normalized = question.strip().lower()
    cached = threat_detector.get_cached()
    audit = await security_auditor.run_audit()

    total_threats = len(cached.threats)
    severity = (
        f"critical={cached.critical_count}, high={cached.high_count}, "
        f"medium={cached.medium_count}, low={cached.low_count}"
    )
    weak_areas = [f.area for f in audit.findings if f.status in ("warn", "fail")]
    weak_summary = ", ".join(weak_areas[:3]) if weak_areas else "none"

    if "known" in normalized or "current" in normalized or "active" in normalized:
        return (
            f"Known threat summary: {total_threats} active findings ({severity}). "
            f"Audit score is {audit.score}/100. Areas needing attention: {weak_summary}."
        )

    if "mitigat" in normalized or "fix" in normalized or "recommend" in normalized:
        recommendations = [f.recommendation for f in audit.findings if f.status in ("warn", "fail")]
        top = recommendations[:2]
        if not top:
            return (
                f"No immediate critical remediation items. Active findings: {total_threats} ({severity}). "
                "Keep firewall enabled, continue patching, and re-run audits regularly."
            )
        return "Top mitigation actions: " + " | ".join(top)

    base = _build_cy_reply(question)
    return (
        f"{base} Live posture: {total_threats} active findings ({severity}), "
        f"audit score {audit.score}/100."
    )


def _build_pm_reply(question: str) -> str:
    normalized = question.strip().lower()

    if "blocker" in normalized:
        return (
            "Primary blockers: valuation provider jitter and one pending compliance packet. "
            "Mitigation is active with cache fallback and finance review queue."
        )

    if "priorit" in normalized:
        return (
            "Top priorities: 1) bank sync stability, 2) classification confidence, "
            "3) approval workflow turnaround, 4) weekly pulse readiness."
        )

    if "status" in normalized or "update" in normalized:
        return (
            "Status snapshot: execution stream is on schedule, with finance and cyber "
            "gates active and no critical delivery delays."
        )

    return (
        "PM received. I will convert this into a scoped work item with owner, deadline, "
        "and acceptance criteria."
    )


_REPLY_BUILDERS = {
    "PA": _build_pa_reply,
    "PM": _build_pm_reply,
    "FC": _build_fc_reply,
    "CY": _build_cy_reply,
}


@router.post("/agent-chat", response_model=AgentChatResponse)
async def agent_chat(payload: AgentChatRequest, request: Request):
    """Generic chat endpoint for any Orbit agent (PA, PM, FC, CY)."""
    code = payload.agent_code.strip().upper()
    if code not in _VALID_AGENT_CODES:
        raise HTTPException(status_code=400, detail=f"Unknown agent_code '{code}'. Valid codes: {sorted(_VALID_AGENT_CODES)}")
    client_ip = request.client.host if request.client else "unknown"
    _enforce_rate_limit(client_ip)
    question = _sanitize_message(payload.message)
    if not question:
        raise HTTPException(status_code=400, detail="Message is required")

    if code == "CY":
        reply = await _build_cy_threat_aware_reply(question)
    else:
        reply = _REPLY_BUILDERS[code](question)

    orbit_store.log_agent_exchange(code, question, reply)
    return AgentChatResponse(reply=reply, agent_code=code)


@router.get("/agent-history/{agent_code}")
async def agent_history(agent_code: str):
    """Return persisted chat history for a specific agent."""
    code = agent_code.strip().upper()
    if code not in _VALID_AGENT_CODES:
        raise HTTPException(status_code=400, detail=f"Unknown agent_code '{code}'.")
    return {"agent_code": code, "history": orbit_store.list_agent_history(code)}


@router.get("/snapshot", response_model=OrbitSnapshotResponse)
async def orbit_snapshot():
    """Return the current Orbit dashboard snapshot and persisted PM chat history."""
    return OrbitSnapshotResponse(**orbit_store.build_snapshot())


@router.post("/pm-chat", response_model=PMChatResponse)
async def pm_chat(payload: PMChatRequest):
    """Return PM-style responses for Orbit UI chat prompts."""
    question = payload.message.strip()
    reply = _build_pm_reply(question)
    orbit_store.log_pm_exchange(question, reply)
    return PMChatResponse(reply=reply)
