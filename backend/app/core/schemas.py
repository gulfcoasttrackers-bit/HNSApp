from __future__ import annotations
from pydantic import BaseModel
from typing import Literal, Optional


# ── Traffic ──────────────────────────────────────────────────────────────────

class InterfaceStats(BaseModel):
    interface: str
    bytes_sent: int
    bytes_recv: int
    packets_sent: int
    packets_recv: int
    bytes_sent_rate: float   # bytes/sec since last sample
    bytes_recv_rate: float


class TrafficSnapshot(BaseModel):
    timestamp: float
    interfaces: list[InterfaceStats]
    total_bytes_sent_rate: float
    total_bytes_recv_rate: float


class TrafficSource(BaseModel):
    protocol: str          # "tcp" | "udp"
    local_addr: str
    local_port: int
    remote_addr: Optional[str]
    remote_port: Optional[int]
    status: str            # ESTABLISHED, LISTEN, TIME_WAIT, …
    pid: Optional[int]
    process_name: Optional[str]


class TrafficSourceList(BaseModel):
    sources: list[TrafficSource]
    total: int
    timestamp: float


# ── Threats ───────────────────────────────────────────────────────────────────

ThreatLevel = Literal["low", "medium", "high", "critical"]


class Threat(BaseModel):
    id: str
    level: ThreatLevel
    category: str        # e.g. "Port Scan", "ARP Spoofing", "Unusual Traffic"
    source_ip: Optional[str]
    description: str
    detected_at: float   # unix timestamp
    active: bool = True


class ThreatList(BaseModel):
    threats: list[Threat]
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int


# ── Audit ─────────────────────────────────────────────────────────────────────

AuditStatus = Literal["pass", "warn", "fail"]


class AuditFinding(BaseModel):
    id: str
    area: str            # e.g. "Firewall", "Open Ports", "Password Policy"
    status: AuditStatus
    title: str
    description: str
    recommendation: str
    last_checked: float


class AuditReport(BaseModel):
    findings: list[AuditFinding]
    pass_count: int
    warn_count: int
    fail_count: int
    score: int           # 0–100
