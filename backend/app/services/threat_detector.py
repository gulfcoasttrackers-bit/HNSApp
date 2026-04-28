"""
Threat Detector Service
Performs lightweight local network threat checks using psutil and basic
heuristics. Produces structured Threat objects at each scan cycle.

Real-world extension points (marked with # EXTEND):
  - Integrate nmap for port-scan detection
  - Integrate scapy ARP watch for ARP spoofing
  - Parse system logs (syslog/auth.log) for brute-force attempts
"""
from __future__ import annotations
import asyncio
import time
import psutil
from typing import Optional
from app.core.schemas import Threat, ThreatList

_active_threats: dict = {}
_traffic_history: list = []  # (ts, sent_rate, recv_rate)

SPIKE_THRESHOLD_BYTES = 10 * 1024 * 1024  # 10 MB/s considered unusual
MAX_HISTORY = 30


def _check_traffic_spike(sent_rate: float, recv_rate: float) -> Optional[Threat]:
    now = time.time()
    _traffic_history.append((now, sent_rate, recv_rate))
    if len(_traffic_history) > MAX_HISTORY:
        _traffic_history.pop(0)

    if len(_traffic_history) < 5:
        return None

    avg_recv = sum(r for _, _, r in _traffic_history[:-1]) / (len(_traffic_history) - 1)
    current_recv = recv_rate

    if avg_recv > 0 and current_recv > avg_recv * 5 and current_recv > SPIKE_THRESHOLD_BYTES:
        return Threat(
            id="spike-inbound",
            level="high",
            category="Unusual Traffic",
            source_ip=None,
            description=f"Inbound traffic spike: {current_recv / 1e6:.1f} MB/s (avg: {avg_recv / 1e6:.1f} MB/s)",
            detected_at=now,
            active=True,
        )
    return None


def _check_open_ports() -> list[Threat]:
    """Flag non-standard listening ports."""
    threats = []
    standard_ports = {22, 80, 443, 8080, 8443, 5432, 3306, 6379, 3000, 5173, 8000}
    try:
        conns = psutil.net_connections(kind="inet")
        for conn in conns:
            if conn.status == "LISTEN" and conn.laddr:
                port = conn.laddr.port
                if port not in standard_ports and port < 1024:
                    tid = f"open-port-{port}"
                    threats.append(Threat(
                        id=tid,
                        level="medium",
                        category="Open Port",
                        source_ip="127.0.0.1",
                        description=f"Non-standard privileged port {port} is listening.",
                        detected_at=time.time(),
                        active=True,
                    ))
    except (psutil.AccessDenied, psutil.NoSuchProcess):
        pass
    return threats


def _check_high_connection_count() -> Optional[Threat]:
    try:
        conns = psutil.net_connections(kind="inet")
        established = [c for c in conns if c.status == "ESTABLISHED"]
        if len(established) > 150:
            return Threat(
                id="high-conn-count",
                level="medium",
                category="Connection Flood",
                source_ip=None,
                description=f"{len(established)} established TCP connections — possible scanning or flood.",
                detected_at=time.time(),
                active=True,
            )
    except psutil.AccessDenied:
        pass
    return None


def _build_threat_list(threats: list[Threat]) -> ThreatList:
    counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    for t in threats:
        counts[t.level] += 1
    return ThreatList(
        threats=threats,
        critical_count=counts["critical"],
        high_count=counts["high"],
        medium_count=counts["medium"],
        low_count=counts["low"],
    )


async def scan(sent_rate: float = 0.0, recv_rate: float = 0.0) -> ThreatList:
    def _run():
        found: dict[str, Threat] = {}

        spike = _check_traffic_spike(sent_rate, recv_rate)
        if spike:
            found[spike.id] = spike

        for t in _check_open_ports():
            found[t.id] = t

        flood = _check_high_connection_count()
        if flood:
            found[flood.id] = flood

        return found

    detected = await asyncio.get_event_loop().run_in_executor(None, _run)
    _active_threats.clear()
    _active_threats.update(detected)
    return _build_threat_list(list(_active_threats.values()))


def get_cached() -> ThreatList:
    return _build_threat_list(list(_active_threats.values()))
