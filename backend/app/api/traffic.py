from __future__ import annotations
import asyncio
import time
import psutil
from typing import Optional
from fastapi import APIRouter
from app.services import traffic_monitor
from app.core.schemas import TrafficSource, TrafficSourceList

router = APIRouter(prefix="/traffic", tags=["traffic"])


@router.get("", response_model_exclude_none=True)
async def get_traffic():
    """Return the latest traffic snapshot."""
    return await traffic_monitor.get_snapshot()


def _get_sources() -> TrafficSourceList:
    results: list[TrafficSource] = []
    seen: set = set()

    # Try system-wide first (works with sudo), fall back to per-process
    try:
        conns = psutil.net_connections(kind="inet")
        proc_map: dict = {}
        for proc in psutil.process_iter(["pid", "name"]):
            try:
                proc_map[proc.pid] = proc.info["name"]
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        for c in conns:
            laddr = c.laddr if c.laddr else None
            raddr = c.raddr if c.raddr else None
            key = (getattr(laddr, "ip", ""), getattr(laddr, "port", 0),
                   getattr(raddr, "ip", ""), getattr(raddr, "port", 0))
            if key in seen:
                continue
            seen.add(key)
            results.append(TrafficSource(
                protocol="tcp" if c.type.name == "SOCK_STREAM" else "udp",
                local_addr=laddr.ip if laddr else "",
                local_port=laddr.port if laddr else 0,
                remote_addr=raddr.ip if raddr else None,
                remote_port=raddr.port if raddr else None,
                status=c.status or "NONE",
                pid=c.pid or None,
                process_name=proc_map.get(c.pid) if c.pid else None,
            ))
    except psutil.AccessDenied:
        # Per-process fallback (no root needed)
        for proc in psutil.process_iter(["pid", "name"]):
            try:
                for c in proc.net_connections(kind="inet"):
                    laddr = c.laddr if c.laddr else None
                    raddr = c.raddr if c.raddr else None
                    key = (getattr(laddr, "ip", ""), getattr(laddr, "port", 0),
                           getattr(raddr, "ip", ""), getattr(raddr, "port", 0))
                    if key in seen:
                        continue
                    seen.add(key)
                    results.append(TrafficSource(
                        protocol="tcp" if c.type.name == "SOCK_STREAM" else "udp",
                        local_addr=laddr.ip if laddr else "",
                        local_port=laddr.port if laddr else 0,
                        remote_addr=raddr.ip if raddr else None,
                        remote_port=raddr.port if raddr else None,
                        status=c.status or "NONE",
                        pid=proc.pid,
                        process_name=proc.info["name"],
                    ))
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

    # Sort: ESTABLISHED first, then LISTEN, then rest; secondary by process name
    _order = {"ESTABLISHED": 0, "LISTEN": 1}
    results.sort(key=lambda s: (_order.get(s.status, 2), s.process_name or ""))

    return TrafficSourceList(sources=results, total=len(results), timestamp=time.time())


@router.get("/sources", response_model=TrafficSourceList)
async def get_traffic_sources():
    """Return active network connections with process and address info."""
    return await asyncio.get_event_loop().run_in_executor(None, _get_sources)
