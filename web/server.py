"""
NEXUS Web Server — FastAPI + WebSocket backend.

Accessible from any device, anywhere in the world.
Serves the NEXUS chat UI and exposes a full REST + WebSocket API.

Endpoints:
  GET  /                  → Chat web interface
  WS   /ws/chat           → Streaming chat (WebSocket)
  POST /api/chat          → Single message (REST)
  GET  /api/status        → System status JSON
  GET  /api/memory        → Memory stats
  GET  /api/knowledge     → Knowledge base entries
  GET  /api/goals         → Autonomous goals
  GET  /api/smarthome     → Smart home device list
  POST /api/smarthome/cmd → Send smart home command
  GET  /api/realtime      → Live world data (weather, news, time)
  POST /api/feedback      → Rate a response
"""

import asyncio
import json
import os
import sys
import time
import logging
import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from nexus.core.engine import NexusEngine
from nexus.personality.persona import Persona, PersonaConfig
from nexus.personality.voice import VoiceEngine

logger = logging.getLogger("nexus.web")

# ── App ──────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="NEXUS AI",
    description="Self-Learning Autonomous AI — Web Interface",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Lock down in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
STATIC_DIR = Path(__file__).parent / "static"
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# ── Global state ─────────────────────────────────────────────────────────────

engine: Optional[NexusEngine] = None
persona: Optional[Persona] = None
daemon = None
smarthome = None
realtime = None
_connected_clients: Dict[str, WebSocket] = {}


# ── Startup / Shutdown ───────────────────────────────────────────────────────

@app.on_event("startup")
async def startup():
    global engine, persona, daemon, smarthome, realtime

    from nexus.smarthome.hub import SmartHomeHub
    from nexus.tools.realtime.world_state import WorldStateTracker

    persona = Persona(PersonaConfig(name="NEXUS"))

    engine = NexusEngine(config={
        "model": os.getenv("NEXUS_MODEL", "llama3.2"),
        "temperature": float(os.getenv("NEXUS_TEMP", "0.7")),
        "memory_path": os.getenv("NEXUS_MEMORY", "./data/memories"),
        "learning_interval": 5,
    })
    await engine.start()

    # Smart home hub
    smarthome = SmartHomeHub()
    await smarthome.initialize()

    # Real-time world tracker
    realtime = WorldStateTracker()
    asyncio.create_task(realtime.start_background_updates())

    # Optional: autonomous daemon
    if os.getenv("NEXUS_AUTONOMOUS", "false").lower() == "true":
        from nexus.autonomous.daemon import AutonomousDaemon
        daemon = AutonomousDaemon(engine=engine, persona=persona)
        await daemon.start()

    logger.info("NEXUS Web Server started.")


@app.on_event("shutdown")
async def shutdown():
    global daemon, engine
    if daemon:
        await daemon.stop()
    if engine:
        await engine.stop()


# ── Request/Response models ──────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None


class SmartHomeCommand(BaseModel):
    device: str
    action: str
    value: Optional[Any] = None


class FeedbackRequest(BaseModel):
    episode_id: str
    rating: float  # 0.0 - 1.0
    comment: Optional[str] = None


# ── HTTP Routes ───────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def index():
    """Serve the main chat web interface."""
    html_path = Path(__file__).parent / "templates" / "index.html"
    if html_path.exists():
        return HTMLResponse(html_path.read_text())
    return HTMLResponse("<h1>NEXUS starting up...</h1>")


@app.post("/api/chat")
async def chat_rest(req: ChatRequest):
    """REST chat endpoint (non-streaming)."""
    if not engine:
        raise HTTPException(503, "NEXUS not ready")
    try:
        response = await engine.chat_once(req.message)
        return {"response": response, "model": engine.llm.active_model}
    except Exception as e:
        raise HTTPException(500, str(e))


@app.get("/api/status")
async def status():
    """Full system status."""
    if not engine:
        return {"status": "starting"}
    s = engine.status()
    rt = realtime.snapshot() if realtime else {}
    sh = smarthome.status() if smarthome else {}
    return {
        **s,
        "realtime": rt,
        "smarthome": sh,
        "connected_clients": len(_connected_clients),
        "autonomous": daemon is not None and (daemon.status().get("running", False) if daemon else False),
    }


@app.get("/api/memory")
async def memory_stats():
    if not engine:
        raise HTTPException(503, "Not ready")
    return {
        "working_memory": engine.working_memory.summarize(),
        "long_term_count": engine.long_term_memory.count(),
        "episodes": engine.episodic_memory.count(),
        "knowledge_entries": engine.knowledge_base.count(),
        "skills": engine.skill_library.count(),
    }


@app.get("/api/knowledge")
async def get_knowledge(category: Optional[str] = None, limit: int = 20):
    if not engine:
        raise HTTPException(503, "Not ready")
    if category:
        entries = engine.knowledge_base.get_by_category(category)
    else:
        entries = engine.knowledge_base._entries[-limit:]
        entries = [{"content": e.content, "category": e.category} for e in entries]
    return {"entries": entries[:limit], "total": engine.knowledge_base.count()}


@app.get("/api/goals")
async def get_goals():
    if not daemon:
        return {"goals": [], "note": "Run with NEXUS_AUTONOMOUS=true to enable goals"}
    return {"goals": daemon.self_director.list_goals()}


@app.get("/api/realtime")
async def get_realtime():
    """Get current world state: weather, news, time, etc."""
    if not realtime:
        return {"error": "World state tracker not initialized"}
    return realtime.snapshot()


@app.get("/api/smarthome")
async def get_smarthome():
    """List all connected smart home devices."""
    if not smarthome:
        return {"devices": [], "connected": False}
    return await smarthome.get_all_devices()


@app.post("/api/smarthome/cmd")
async def smarthome_command(cmd: SmartHomeCommand):
    """Send a command to a smart home device."""
    if not smarthome:
        raise HTTPException(503, "Smart home hub not initialized")
    result = await smarthome.execute(cmd.device, cmd.action, cmd.value)
    return result


@app.post("/api/feedback")
async def feedback(req: FeedbackRequest):
    """Submit feedback for a response."""
    if not engine:
        raise HTTPException(503, "Not ready")
    await engine.episodic_memory.set_feedback(req.episode_id, req.rating)
    return {"status": "ok"}


@app.get("/api/models")
async def list_models():
    if not engine:
        raise HTTPException(503, "Not ready")
    models = await engine.llm.list_models()
    return {"models": models, "active": engine.llm.active_model}


@app.post("/api/models/{model_name}")
async def switch_model(model_name: str):
    if not engine:
        raise HTTPException(503, "Not ready")
    engine.llm.active_model = model_name
    return {"active": model_name}


# ── WebSocket ─────────────────────────────────────────────────────────────────

@app.websocket("/ws/chat")
async def websocket_chat(ws: WebSocket):
    """
    Streaming WebSocket chat endpoint.
    Client sends: {"message": "..."}
    Server streams: {"type": "token", "data": "..."} per token
                    {"type": "done", "latency": 1.23} when complete
                    {"type": "notification", "data": "..."} for proactive alerts
    """
    await ws.accept()
    client_id = str(uuid.uuid4())[:8]
    _connected_clients[client_id] = ws
    logger.info(f"WebSocket client connected: {client_id}")

    # Register notification callback for this client
    if daemon:
        async def push_notification(notif):
            try:
                await ws.send_json({
                    "type": "notification",
                    "severity": notif.severity,
                    "title": notif.title,
                    "data": notif.message,
                })
            except Exception:
                pass
        daemon.notifier.register_callback(push_notification)

    try:
        # Send welcome
        await ws.send_json({
            "type": "system",
            "data": f"{persona.name if persona else 'NEXUS'} connected. Model: {engine.llm.active_model if engine else 'loading'}",
        })

        while True:
            raw = await ws.receive_text()
            try:
                payload = json.loads(raw)
                message = payload.get("message", "").strip()
            except json.JSONDecodeError:
                message = raw.strip()

            if not message:
                continue

            # Inject real-time context if available
            if realtime:
                context = realtime.context_string()
                if context:
                    engine.working_memory.add_context(context)

            # Stream response
            t0 = time.monotonic()
            await ws.send_json({"type": "start"})

            async for token in engine.chat(message):
                await ws.send_json({"type": "token", "data": token})

            elapsed = round(time.monotonic() - t0, 2)
            await ws.send_json({
                "type": "done",
                "latency": elapsed,
                "model": engine.llm.active_model,
            })

    except WebSocketDisconnect:
        logger.info(f"Client disconnected: {client_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        try:
            await ws.send_json({"type": "error", "data": str(e)})
        except Exception:
            pass
    finally:
        _connected_clients.pop(client_id, None)


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "web.server:app",
        host="0.0.0.0",
        port=int(os.getenv("NEXUS_PORT", "8080")),
        reload=False,
        log_level="info",
    )
