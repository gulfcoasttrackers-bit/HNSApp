from __future__ import annotations

import sqlite3
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

_DB_PATH = Path(__file__).resolve().parents[2] / "orbit.sqlite3"
_LOCK = threading.Lock()
_INITIALIZED = False

_BASE_AGENTS = [
    {
        "code": "PA",
        "initials": "PA",
        "role": "Lead Personal Assistant",
        "name": "Chief of Staff",
        "statusClass": "status-good",
        "caption": "Primary interface translating intent to execution while preserving approvals and timing control.",
        "seed_updates": [
            "Prepared one-click approvals for weekly review.",
            "Escalation matrix refreshed for Level Red events.",
            "Aligned PM and Finance on next delivery gate.",
        ],
    },
    {
        "code": "PM",
        "initials": "PM",
        "role": "Project Manager",
        "name": "Build Engine",
        "statusClass": "status-focus",
        "caption": "Owns milestones, sprint throughput, and production readiness for Aegis Solo workflows.",
        "seed_updates": [
            "PM desk online. Ask for sprint status, blockers, or priorities.",
            "Current focus: bank sync resilience and valuation API consistency.",
            "Roadmap remains centered on approval flow reliability.",
        ],
    },
    {
        "code": "FC",
        "initials": "FC",
        "role": "Finance & Compliance",
        "name": "Transaction Guardian",
        "statusClass": "status-good",
        "caption": "Verifies rights, agreements, and ledger treatment before any capital movement.",
        "seed_updates": [
            "Document pack tagged: capital call and subscription agreement.",
            "Ownership rights checklist completed for pending transfer.",
            "Audit evidence bundle exported for weekly archive.",
        ],
    },
    {
        "code": "CY",
        "initials": "CY",
        "role": "Cybersecurity Specialist",
        "name": "Aegis Fortress",
        "statusClass": "status-alert",
        "caption": "Monitors exposure posture and enforces unhackable transfer and credential workflows.",
        "seed_updates": [
            "No leaked account identifiers detected in latest pass.",
            "Hardware-key control validated across approval path.",
            "Monitoring rules tuned for suspicious transfer patterns.",
        ],
    },
]

_WORKFLOW = [
    {"item": "PM scope freeze for sprint alpha", "owner": "PM", "status": "Ready"},
    {"item": "Transfer rights packet review", "owner": "Finance", "status": "Pending Signoff"},
    {"item": "MFA and hardware key compliance check", "owner": "Cyber", "status": "In Progress"},
    {"item": "User one-click approvals summary", "owner": "Lead PA", "status": "Prepared"},
]

_WEEKLY_AGENDA = [
    "PM: bank sync stability and valuation API latency",
    "Finance/Legal: new capital calls and rights verification",
    "Cyber: shield score trend and suspicious activity review",
    "Lead PA: one-click approvals and decision requests",
]


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _connect() -> sqlite3.Connection:
    connection = sqlite3.connect(_DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def _seed_if_empty(connection: sqlite3.Connection) -> None:
    update_count = connection.execute("SELECT COUNT(*) FROM agent_updates").fetchone()[0]
    if update_count == 0:
        for agent in _BASE_AGENTS:
            for entry in agent["seed_updates"]:
                connection.execute(
                    "INSERT INTO agent_updates(agent_code, text, created_at) VALUES (?, ?, ?)",
                    (agent["code"], entry, _utc_now()),
                )

    pm_count = connection.execute("SELECT COUNT(*) FROM pm_chat_messages").fetchone()[0]
    if pm_count == 0:
        for entry in _BASE_AGENTS[1]["seed_updates"][:2]:
            connection.execute(
                "INSERT INTO pm_chat_messages(author, text, created_at) VALUES (?, ?, ?)",
                ("pm", entry, _utc_now()),
            )

    # Seed agent_chat_messages for all agents if empty
    chat_count = connection.execute("SELECT COUNT(*) FROM agent_chat_messages").fetchone()[0]
    if chat_count == 0:
        for code, messages in _AGENT_SEED_CHAT.items():
            for msg in messages:
                connection.execute(
                    "INSERT INTO agent_chat_messages(agent_code, author, text, created_at) VALUES (?, ?, ?, ?)",
                    (code, code.lower(), msg, _utc_now()),
                )

    connection.commit()


_AGENT_SEED_CHAT: Dict[str, List[str]] = {
    "PA": [
        "PA desk online. Tracking agent activities and approvals.",
        "One-click approval queue is ready for this week.",
        "No critical schedule deviations detected.",
    ],
    "PM": [
        "PM desk online. Ask for sprint status, blockers, or priorities.",
        "Current focus: bank sync resilience and valuation API consistency.",
        "Roadmap remains centered on approval flow reliability.",
    ],
    "FC": [
        "Finance desk online. Capital call review queue is clear.",
        "Ledger audit for this cycle shows no anomalies.",
        "All subscription agreements reviewed and rights confirmed.",
    ],
    "CY": [
        "Cyber desk online. No active breach indicators detected.",
        "MFA posture confirmed across all primary account workflows.",
        "Exposure monitoring running at standard sensitivity.",
    ],
}


def init_store() -> None:
    global _INITIALIZED
    if _INITIALIZED:
        return

    with _LOCK:
        if _INITIALIZED:
            return

        with _connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS pm_chat_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    author TEXT NOT NULL,
                    text TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS agent_updates (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    agent_code TEXT NOT NULL,
                    text TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS agent_chat_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    agent_code TEXT NOT NULL,
                    author TEXT NOT NULL,
                    text TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            _seed_if_empty(connection)

        _INITIALIZED = True


def list_pm_history(limit: int = 8) -> List[Dict[str, Any]]:
    init_store()
    with _connect() as connection:
        rows = connection.execute(
            "SELECT author, text, created_at FROM pm_chat_messages ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()

    history = [dict(row) for row in rows]
    history.reverse()
    return history


def log_pm_exchange(question: str, reply: str) -> List[Dict[str, Any]]:
    init_store()
    created_at = _utc_now()

    with _connect() as connection:
        connection.execute(
            "INSERT INTO pm_chat_messages(author, text, created_at) VALUES (?, ?, ?)",
            ("user", question, created_at),
        )
        connection.execute(
            "INSERT INTO pm_chat_messages(author, text, created_at) VALUES (?, ?, ?)",
            ("pm", reply, _utc_now()),
        )
        connection.execute(
            "INSERT INTO agent_updates(agent_code, text, created_at) VALUES (?, ?, ?)",
            ("PM", f"User asked: {question}", created_at),
        )
        connection.execute(
            "INSERT INTO agent_updates(agent_code, text, created_at) VALUES (?, ?, ?)",
            ("PM", reply, _utc_now()),
        )
        connection.commit()

    return list_pm_history()


def list_agent_history(agent_code: str, limit: int = 20) -> List[Dict[str, Any]]:
    init_store()
    with _connect() as connection:
        rows = connection.execute(
            "SELECT author, text, created_at FROM agent_chat_messages WHERE agent_code = ? ORDER BY id DESC LIMIT ?",
            (agent_code, limit),
        ).fetchall()

    history = [dict(row) for row in rows]
    history.reverse()
    return history


def log_agent_exchange(agent_code: str, question: str, reply: str) -> List[Dict[str, Any]]:
    init_store()
    created_at = _utc_now()

    with _connect() as connection:
        connection.execute(
            "INSERT INTO agent_chat_messages(agent_code, author, text, created_at) VALUES (?, ?, ?, ?)",
            (agent_code, "user", question, created_at),
        )
        connection.execute(
            "INSERT INTO agent_chat_messages(agent_code, author, text, created_at) VALUES (?, ?, ?, ?)",
            (agent_code, agent_code.lower(), reply, _utc_now()),
        )
        connection.execute(
            "INSERT INTO agent_updates(agent_code, text, created_at) VALUES (?, ?, ?)",
            (agent_code, reply, _utc_now()),
        )
        # Keep pm_chat_messages in sync for PM backward compat
        if agent_code == "PM":
            connection.execute(
                "INSERT INTO pm_chat_messages(author, text, created_at) VALUES (?, ?, ?)",
                ("user", question, created_at),
            )
            connection.execute(
                "INSERT INTO pm_chat_messages(author, text, created_at) VALUES (?, ?, ?)",
                ("pm", reply, _utc_now()),
            )
        connection.commit()

    return list_agent_history(agent_code)


def _recent_updates(agent_code: str, limit: int = 3) -> List[str]:
    with _connect() as connection:
        rows = connection.execute(
            "SELECT text FROM agent_updates WHERE agent_code = ? ORDER BY id DESC LIMIT ?",
            (agent_code, limit),
        ).fetchall()

    items = [row["text"] for row in rows]
    items.reverse()
    return items


def build_snapshot() -> Dict[str, Any]:
    init_store()
    step = int(time.time() // 8)

    agents = []
    for index, agent in enumerate(_BASE_AGENTS):
        status_prefix = "Alert" if agent["code"] == "CY" and step % 3 == 1 else "Online"
        status_suffix = "Sync reliability workstream active" if agent["code"] == "PM" else "Monitoring active"
        recent = _recent_updates(agent["code"])
        agents.append(
            {
                "initials": agent["initials"],
                "role": agent["role"],
                "name": agent["name"],
                "statusClass": agent["statusClass"],
                "caption": agent["caption"],
                "status": f"{status_prefix} | {status_suffix}",
                "recent": recent,
            }
        )

    pulse = {"value": "Amber - Exposure Watch", "color": "#d17f12"} if step % 3 == 1 else {"value": "Green - Stable", "color": "#2a9d6f"}

    return {
        "pulse": pulse,
        "agents": agents,
        "workflow": _WORKFLOW,
        "weeklyPulse": {
            "date": datetime.now().strftime("%m/%d/%Y"),
            "duration": "15 minutes",
            "shield": "Amber" if step % 3 == 1 else "Green",
            "agenda": _WEEKLY_AGENDA,
        },
        "chatHistory": list_agent_history("PA"),
        "agentHistories": {
            agent["code"]: list_agent_history(agent["code"], limit=20)
            for agent in _BASE_AGENTS
        },
    }
