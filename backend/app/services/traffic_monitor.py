"""
Traffic Monitor Service
Uses psutil to read real per-interface network I/O counters.
Calculates byte rates by diffing consecutive samples.
"""
from __future__ import annotations
import asyncio
import time
import psutil
from typing import Optional
from app.core.schemas import InterfaceStats, TrafficSnapshot

_prev_counters: dict = {}
_prev_time: float = 0.0
_latest_snapshot: Optional[TrafficSnapshot] = None


def _sample() -> TrafficSnapshot:
    global _prev_counters, _prev_time

    now = time.time()
    elapsed = now - _prev_time if _prev_time else 1.0
    raw = psutil.net_io_counters(pernic=True)

    interfaces: list[InterfaceStats] = []
    total_sent_rate = 0.0
    total_recv_rate = 0.0

    for iface, stats in raw.items():
        prev = _prev_counters.get(iface)
        if prev and elapsed > 0:
            sent_rate = max(0.0, (stats.bytes_sent - prev[0]) / elapsed)
            recv_rate = max(0.0, (stats.bytes_recv - prev[1]) / elapsed)
        else:
            sent_rate = recv_rate = 0.0

        interfaces.append(InterfaceStats(
            interface=iface,
            bytes_sent=stats.bytes_sent,
            bytes_recv=stats.bytes_recv,
            packets_sent=stats.packets_sent,
            packets_recv=stats.packets_recv,
            bytes_sent_rate=round(sent_rate, 2),
            bytes_recv_rate=round(recv_rate, 2),
        ))

        _prev_counters[iface] = (
            stats.bytes_sent, stats.bytes_recv,
            stats.packets_sent, stats.packets_recv,
        )
        total_sent_rate += sent_rate
        total_recv_rate += recv_rate

    _prev_time = now

    return TrafficSnapshot(
        timestamp=now,
        interfaces=interfaces,
        total_bytes_sent_rate=round(total_sent_rate, 2),
        total_bytes_recv_rate=round(total_recv_rate, 2),
    )


async def get_snapshot() -> TrafficSnapshot:
    global _latest_snapshot
    _latest_snapshot = await asyncio.get_event_loop().run_in_executor(None, _sample)
    return _latest_snapshot


def get_cached_snapshot() -> Optional[TrafficSnapshot]:
    return _latest_snapshot
