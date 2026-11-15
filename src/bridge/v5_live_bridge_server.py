"""
V5 LIVE WEBSOCKET RELAY BRIDGE
Holding V5 Apollo — Capitania V5 Games (:3014)
Servidor de retransmissão WebSocket para entrega de eventos locais/remotos para o OBS Studio.
"""

import json
import time
import sys

# Blindagem contra CP1252 do console Windows
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

from typing import Dict, Set, Optional
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

app = FastAPI(
    title="V5 Live WebSocket Bridge",
    description="Retransmissor WebSocket de eventos para Fontes de Navegador OBS",
    version="1.0.0"
)

# Habilitar CORS irrestrito para conexões locais do OBS e simuladores
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =============================================================================
# MODELO DE DADOS DE EVENTOS
# =============================================================================
class LiveEventPayload(BaseModel):
    streamer: str = Field(default="streamer_v5", description="Identificador da sala/canal")
    type: str = Field(default="comment", description="comment, gift, like, vote, command")
    action: Optional[str] = Field(default=None, description="Ação específica (push, boost, drop, vote)")
    team: Optional[str] = Field(default=None, description="Identificador de time (A, B ou custom)")
    user: Optional[str] = Field(default="@viewer", description="Nome de usuário do chat real")
    comment: Optional[str] = Field(default=None, description="Texto digitado no chat")
    giftName: Optional[str] = Field(default=None, description="Nome do presente (ex: Rose, Lion)")
    value: Optional[float] = Field(default=1.0, description="Valor do presente")
    weight: Optional[float] = Field(default=1.0, description="Peso ponderado")

# =============================================================================
# GERENCIADOR DE CONEXÕES WEBSOCKET
# =============================================================================
class ConnectionManager:
    def __init__(self):
        self.rooms: Dict[str, Set[WebSocket]] = {}
        self.total_dispatched: int = 0
        self.start_time: float = time.time()

    async def connect(self, websocket: WebSocket, room_id: str):
        await websocket.accept()
        if room_id not in self.rooms:
            self.rooms[room_id] = set()
        self.rooms[room_id].add(websocket)

        welcome_msg = {
            "type": "BRIDGE_CONNECTED",
            "room": room_id,
            "clients_in_room": len(self.rooms[room_id]),
            "timestamp": int(time.time() * 1000)
        }
        await websocket.send_text(json.dumps(welcome_msg))

    def disconnect(self, websocket: WebSocket, room_id: str):
        if room_id in self.rooms and websocket in self.rooms[room_id]:
            self.rooms[room_id].remove(websocket)
            if not self.rooms[room_id]:
                del self.rooms[room_id]

    async def broadcast_to_room(self, room_id: str, message: dict) -> int:
        if room_id not in self.rooms or not self.rooms[room_id]:
            return 0

        dead_sockets = set()
        dispatched = 0
        serialized = json.dumps(message)

        for ws in self.rooms[room_id]:
            try:
                await ws.send_text(serialized)
                dispatched += 1
            except Exception:
                dead_sockets.add(ws)

        for dead in dead_sockets:
            self.disconnect(dead, room_id)

        self.total_dispatched += dispatched
        return dispatched

manager = ConnectionManager()

# =============================================================================
# ENDPOINTS REST
# =============================================================================
@app.get("/health")
def health_check():
    uptime_sec = int(time.time() - manager.start_time)
    active_rooms = len(manager.rooms)
    active_clients = sum(len(clients) for clients in manager.rooms.values())
    return {
        "status": "healthy",
        "service": "V5 Live WebSocket Bridge",
        "port": 3014,
        "uptime_seconds": uptime_sec,
        "active_rooms": active_rooms,
        "active_clients": active_clients,
        "total_dispatched": manager.total_dispatched,
        "rooms": {room: len(clients) for room, clients in manager.rooms.items()}
    }

@app.post("/api/v1/event")
async def inject_event(event: LiveEventPayload):
    """
    Recebe um evento e retransmite para os WebSockets conectados na sala do streamer.
    """
    payload = event.dict()
    payload["timestamp"] = int(time.time() * 1000)

    dispatched = await manager.broadcast_to_room(event.streamer, payload)
    return {
        "status": "dispatched",
        "room": event.streamer,
        "clients_reached": dispatched,
        "payload": payload
    }

# =============================================================================
# ENDPOINT WEBSOCKET
# =============================================================================
@app.websocket("/ws/live/{streamer_token}")
async def websocket_live_endpoint(websocket: WebSocket, streamer_token: str):
    await manager.connect(websocket, streamer_token)
    try:
        while True:
            data_text = await websocket.receive_text()
            try:
                data = json.loads(data_text)
                if data.get("type") == "PING":
                    await websocket.send_text(json.dumps({
                        "type": "PONG",
                        "timestamp": int(time.time() * 1000)
                    }))
                elif data.get("type") in ["comment", "gift", "like", "vote", "action"]:
                    data["streamer"] = streamer_token
                    data["timestamp"] = int(time.time() * 1000)
                    await manager.broadcast_to_room(streamer_token, data)
            except json.JSONDecodeError:
                pass
    except WebSocketDisconnect:
        manager.disconnect(websocket, streamer_token)
    except Exception:
        manager.disconnect(websocket, streamer_token)

if __name__ == "__main__":
    print("⚡ [V5 LIVE BRIDGE] Servidor de Retransmissão WebSocket rodando na porta :3014...")
    uvicorn.run(app, host="0.0.0.0", port=3014, log_level="warning")
