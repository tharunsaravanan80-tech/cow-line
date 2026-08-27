"""CowTwin Live API — modular FastAPI demo backend with streaming telemetry."""
from __future__ import annotations

import asyncio
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter, FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field


ROOT = Path(__file__).parent
random.seed(42)

COWS: list[dict[str, Any]] = [
    {"id": "CT-1042", "name": "Lakshmi", "breed": "HF Cross", "lactation": 2, "days": 146, "risk": 86, "condition": "Mastitis risk", "scc": 418, "yield": 18.4, "activity": 42, "last_seen": "Now"},
    {"id": "CT-1088", "name": "Kaveri", "breed": "Jersey", "lactation": 3, "days": 88, "risk": 72, "condition": "Heat stress", "scc": 244, "yield": 15.1, "activity": 57, "last_seen": "1m ago"},
    {"id": "CT-1067", "name": "Meera", "breed": "Sahiwal", "lactation": 1, "days": 114, "risk": 48, "condition": "Monitor activity", "scc": 174, "yield": 12.8, "activity": 68, "last_seen": "Now"},
    {"id": "CT-1103", "name": "Nandini", "breed": "HF Cross", "lactation": 4, "days": 209, "risk": 31, "condition": "Stable", "scc": 132, "yield": 21.2, "activity": 76, "last_seen": "2m ago"},
    {"id": "CT-1091", "name": "Ganga", "breed": "Jersey", "lactation": 2, "days": 62, "risk": 19, "condition": "Stable", "scc": 108, "yield": 17.5, "activity": 82, "last_seen": "Now"},
    {"id": "CT-1054", "name": "Ponni", "breed": "Gir", "lactation": 3, "days": 171, "risk": 64, "condition": "Yield deviation", "scc": 231, "yield": 13.6, "activity": 63, "last_seen": "3m ago"},
    {"id": "CT-1120", "name": "Malli", "breed": "HF Cross", "lactation": 1, "days": 126, "risk": 22, "condition": "Stable", "scc": 119, "yield": 19.6, "activity": 79, "last_seen": "Now"},
    {"id": "CT-1019", "name": "Thendral", "breed": "Sahiwal", "lactation": 2, "days": 191, "risk": 55, "condition": "Monitor SCC", "scc": 201, "yield": 14.9, "activity": 65, "last_seen": "5m ago"},
]


def risk_state(score: int) -> str:
    return "high" if score >= 70 else "watch" if score >= 40 else "healthy"


def public_cow(cow: dict[str, Any]) -> dict[str, Any]:
    return {**cow, "status": risk_state(cow["risk"])}


class TelemetryIn(BaseModel):
    cow_id: str
    scc: int | None = Field(None, ge=0)
    yield_liters: float | None = Field(None, ge=0)
    activity: int | None = Field(None, ge=0, le=100)


class TreatmentIn(BaseModel):
    cow_id: str
    treatment: str
    dosage: str
    notes: str = ""


class ConnectionManager:
    def __init__(self) -> None:
        self.connections: set[WebSocket] = set()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self.connections.add(ws)

    def disconnect(self, ws: WebSocket) -> None:
        self.connections.discard(ws)

    async def broadcast(self, message: dict[str, Any]) -> None:
        stale = []
        for ws in self.connections:
            try:
                await ws.send_json(message)
            except Exception:
                stale.append(ws)
        for ws in stale:
            self.disconnect(ws)


manager = ConnectionManager()
auth = APIRouter(prefix="/api/auth", tags=["Auth service"])
ingestion = APIRouter(prefix="/api/ingestion", tags=["Ingestion service"])
inference = APIRouter(prefix="/api/inference", tags=["ML inference service"])
advisor = APIRouter(prefix="/api/advisor", tags=["Advisor / RAG service"])
alerts = APIRouter(prefix="/api/alerts", tags=["Alert dispatch service"])
analytics = APIRouter(prefix="/api/analytics", tags=["Analytics service"])


@auth.post("/demo-login")
async def demo_login() -> dict[str, str]:
    return {"access_token": "demo-farmer-token", "role": "farmer", "token_type": "bearer"}


@ingestion.post("/telemetry")
async def ingest_telemetry(reading: TelemetryIn) -> dict[str, Any]:
    cow = next((item for item in COWS if item["id"] == reading.cow_id), None)
    if not cow:
        raise HTTPException(404, "Cow not found")
    if reading.scc is not None: cow["scc"] = reading.scc
    if reading.yield_liters is not None: cow["yield"] = reading.yield_liters
    if reading.activity is not None: cow["activity"] = reading.activity
    cow["risk"] = min(99, max(5, int(cow["scc"] / 7 + (100 - cow["activity"]) * .45 + max(0, 17 - cow["yield"]) * 2)))
    payload = {"type": "telemetry", "cow": public_cow(cow), "at": datetime.now(timezone.utc).isoformat()}
    await manager.broadcast(payload)
    return payload


@inference.get("/cows")
async def list_cows() -> list[dict[str, Any]]:
    return [public_cow(cow) for cow in COWS]


@inference.get("/cows/{cow_id}")
async def cow_detail(cow_id: str) -> dict[str, Any]:
    cow = next((item for item in COWS if item["id"] == cow_id), None)
    if not cow:
        raise HTTPException(404, "Cow not found")
    return {
        **public_cow(cow),
        "twin": {"body_condition": "3.25 / 5", "rumination": "462 min", "genomic_line": "A2A2", "comfort_index": 82, "calving_window": "18 Nov 2026"},
        "trends": {"labels": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Today"], "scc": [168, 180, 212, 230, 278, 351, cow["scc"]], "yield": [20.3, 20.5, 19.8, 19.7, 19.2, 18.9, cow["yield"]], "activity": [73, 71, 64, 61, 55, 49, cow["activity"]]},
        "explanation": "SCC has risen 42% over 72 hours while activity fell below Lakshmi's baseline. This combination indicates elevated subclinical mastitis likelihood.",
        "recommendation": "Inspect udder and strip milk this morning. Collect a CMT sample before any treatment; refer if clinical signs appear."
    }


@advisor.post("/ask")
async def ask_advisor(question: dict[str, str]) -> dict[str, str]:
    text = question.get("question", "").lower()
    if "lakshmi" in text or "mastitis" in text:
        answer = "Lakshmi's risk is driven by a sharply rising SCC (418k/ml) plus a 31% activity drop. Check for heat, swelling or clots, then run a CMT before treatment."
    elif "feed" in text or "yield" in text:
        answer = "Three cows show yield deviation. Check water availability and TMR consistency first; heat load is moderate this afternoon."
    else:
        answer = "Your herd is stable overall. Two animals need attention today: Lakshmi (mastitis risk) and Kaveri (heat stress)."
    return {"answer": answer, "sources": "CowTwin telemetry · Farm protocol v2.4"}


@alerts.get("/active")
async def active_alerts() -> list[dict[str, str]]:
    return [{"cow": "Lakshmi", "severity": "critical", "message": "Mastitis probability 86% — inspect today"}, {"cow": "Kaveri", "severity": "watch", "message": "Heat stress pattern detected"}]


@analytics.get("/dashboard")
async def dashboard() -> dict[str, Any]:
    return {"herd_size": 128, "healthy": 113, "watch": 11, "high": 4, "yield": 17.8, "yield_delta": 0.6, "sync": "Live", "updated": datetime.now(timezone.utc).isoformat()}


@analytics.get("/heatmap")
async def heatmap() -> dict[str, Any]:
    return {"areas": [{"name": "Thiruvallur", "x": 25, "y": 35, "level": "high", "count": 9}, {"name": "Kanchipuram", "x": 52, "y": 55, "level": "watch", "count": 5}, {"name": "Chengalpattu", "x": 74, "y": 28, "level": "healthy", "count": 2}, {"name": "Tiruvannamalai", "x": 46, "y": 78, "level": "watch", "count": 4}]}


@alerts.post("/treatments")
async def log_treatment(treatment: TreatmentIn) -> dict[str, str]:
    return {"status": "logged", "message": f"Treatment for {treatment.cow_id} added to the clinical record."}


app = FastAPI(title="CowTwin Live API", version="0.1.0", description="Real-time herd intelligence API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
for router in (auth, ingestion, inference, advisor, alerts, analytics):
    app.include_router(router)


@app.websocket("/ws/live")
async def live_updates(ws: WebSocket) -> None:
    await manager.connect(ws)
    try:
        await ws.send_json({"type": "connected", "message": "Live telemetry stream active"})
        while True:
            await asyncio.sleep(3)
            cow = random.choice(COWS)
            cow["risk"] = min(98, max(8, cow["risk"] + random.choice([-2, -1, 0, 1, 2])))
            cow["activity"] = min(98, max(22, cow["activity"] + random.choice([-2, -1, 0, 1, 2])))
            await ws.send_json({"type": "telemetry", "cow": public_cow(cow), "at": datetime.now(timezone.utc).isoformat()})
    except WebSocketDisconnect:
        manager.disconnect(ws)


app.mount("/", StaticFiles(directory=ROOT / "static", html=True), name="frontend")
