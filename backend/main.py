"""
Main FastAPI application entry point.
Hosts REST endpoints + a WebSocket /ws/live that pushes traffic
and threat data to all connected clients every N seconds.
"""
from __future__ import annotations
import asyncio
import json
import time
from contextlib import asynccontextmanager
from typing import List

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api import traffic as traffic_router
from app.api import threats as threats_router
from app.api import audit as audit_router
from app.api import orbit as orbit_router
from app.services import traffic_monitor, threat_detector


# ── WebSocket connection manager ──────────────────────────────────────────────

class ConnectionManager:
    def __init__(self):
        self.active: List[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.append(ws)

    def disconnect(self, ws: WebSocket):
        if ws in self.active:
            self.active.remove(ws)

    async def broadcast(self, data: dict):
        dead = []
        for ws in self.active:
            try:
                await ws.send_text(json.dumps(data))
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)


manager = ConnectionManager()


# ── Background push task ──────────────────────────────────────────────────────

async def _push_loop():
    while True:
        try:
            snapshot = await traffic_monitor.get_snapshot()
            threats = await threat_detector.scan(
                sent_rate=snapshot.total_bytes_sent_rate,
                recv_rate=snapshot.total_bytes_recv_rate,
            )
            payload = {
                "type": "live",
                "timestamp": time.time(),
                "traffic": snapshot.model_dump(),
                "threats": threats.model_dump(),
            }
            await manager.broadcast(payload)
        except asyncio.CancelledError:
            break
        except Exception:
            pass
        await asyncio.sleep(settings.ws_push_interval)


# ── Lifespan (replaces deprecated on_event) ───────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(_push_loop())
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(traffic_router.router, prefix="/api/v1")
app.include_router(threats_router.router, prefix="/api/v1")
app.include_router(audit_router.router, prefix="/api/v1")
app.include_router(orbit_router.router, prefix="/api/v1")


@app.websocket("/ws/live")
async def websocket_live(ws: WebSocket):
    await manager.connect(ws)
    try:
        while True:
            await asyncio.sleep(30)
    except WebSocketDisconnect:
        manager.disconnect(ws)


@app.get("/health")
async def health():
    return {"status": "ok", "app": settings.app_name}
