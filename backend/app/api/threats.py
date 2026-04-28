from fastapi import APIRouter
from app.services import threat_detector, traffic_monitor

router = APIRouter(prefix="/threats", tags=["threats"])


@router.get("")
async def get_threats():
    """Return current active threats."""
    snapshot = traffic_monitor.get_cached_snapshot()
    sent = snapshot.total_bytes_sent_rate if snapshot else 0.0
    recv = snapshot.total_bytes_recv_rate if snapshot else 0.0
    return await threat_detector.scan(sent_rate=sent, recv_rate=recv)
