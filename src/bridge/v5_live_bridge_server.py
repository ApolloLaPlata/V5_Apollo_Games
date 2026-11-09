"""
V5 LIVE WEBSOCKET BRIDGE SERVER
Holding V5 Apollo — Capitania V5 Games (:3014)
Infraestrutura de Rede Soberana para Injeção Remota de Comandos e Presentes no OBS Studio e V5 Broadcaster
"""

import asyncio
import json
import time
import sys

# Blindagem contra CP1252 do console Windows
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

from typing import Dict, Set, Optional, Any
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

app = FastAPI(
    title="V5 Live WebSocket Bridge Server",
    description="Ponte de Baixa Latência (<5ms) para Injeção de Comentários e Presentes no OBS Studio",
    version="1.0.0"
)

# Habilitar CORS irrestrito para OBS Browser Source, WebViews e Localhost
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =============================================================================
# MODELOS DE DADOS
# =============================================================================
class LiveEventPayload(BaseModel):
    streamer: str = Field(default="streamer_v5", description="Token ou ID da sala do streamer")
    type: str = Field(default="comment", description="comment, gift, like, vote, command")
    action: Optional[str] = Field(default=None, description="push, boost, drop, vote")
    team: Optional[str] = Field(default=None, description="A, B ou custom")
    user: Optional[str] = Field(default="@espectador", description="Nome de usuário do chat")
    comment: Optional[str] = Field(default=None, description="Texto digitado no chat (ex: 1, 2)")
    giftName: Optional[str] = Field(default=None, description="Nome do presente (ex: Rosa, Leao)")
    value: Optional[float] = Field(default=1.0, description="Valor ou moedas do presente")
    weight: Optional[float] = Field(default=1.0, description="Peso ponderado para o motor de física")

class StressTestPayload(BaseModel):
    streamer: str = Field(default="streamer_v5", description="Token da sala")
    count: int = Field(default=50, description="Quantidade de eventos a injetar")
    delay_ms: int = Field(default=20, description="Intervalo entre eventos em milissegundos")
    teamA_ratio: float = Field(default=0.5, description="Proporção de votos para o Time A")
    include_gifts: bool = Field(default=True, description="Incluir super presentes no burst")

# =============================================================================
# GERENCIADOR DE CONEXÕES WEBSOCKET
# =============================================================================
class ConnectionManager:
    def __init__(self):
        # Mapeamento: streamer_token -> Set de WebSockets ativos (Browser Sources)
        self.rooms: Dict[str, Set[WebSocket]] = {}
        self.total_messages_dispatched: int = 0
        self.total_connections_opened: int = 0
        self.start_time: float = time.time()

    async def connect(self, websocket: WebSocket, streamer: str):
        await websocket.accept()
        if streamer not in self.rooms:
            self.rooms[streamer] = set()
        self.rooms[streamer].add(websocket)
        self.total_connections_opened += 1
        
        # Enviar mensagem de boas-vindas / handshake
        welcome_msg = {
            "type": "BRIDGE_CONNECTED",
            "streamer": streamer,
            "clients_in_room": len(self.rooms[streamer]),
            "timestamp": int(time.time() * 1000)
        }
        await websocket.send_text(json.dumps(welcome_msg))

    def disconnect(self, websocket: WebSocket, streamer: str):
        if streamer in self.rooms and websocket in self.rooms[streamer]:
            self.rooms[streamer].remove(websocket)
            if not self.rooms[streamer]:
                del self.rooms[streamer]

    async def broadcast_to_streamer(self, streamer: str, message: dict) -> int:
        """Envia mensagem para todos os navegadores/fontes OBS ouvindo esta sala"""
        if streamer not in self.rooms or not self.rooms[streamer]:
            return 0
        
        dead_sockets = set()
        dispatched = 0
        serialized = json.dumps(message)
        
        for ws in self.rooms[streamer]:
            try:
                await ws.send_text(serialized)
                dispatched += 1
            except Exception:
                dead_sockets.add(ws)

        # Limpar conexões inativas
        for dead in dead_sockets:
            self.disconnect(dead, streamer)

        self.total_messages_dispatched += dispatched
        return dispatched

manager = ConnectionManager()

# =============================================================================
# ENDPOINTS REST HTTP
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
        "total_dispatched": manager.total_messages_dispatched,
        "rooms": {room: len(clients) for room, clients in manager.rooms.items()}
    }

@app.post("/api/v1/event")
async def inject_event(event: LiveEventPayload):
    """
    Recebe um evento de chat/presente via HTTP POST e despacha imediatamente
    para todas as Fontes de Navegador OBS conectadas na sala do streamer.
    """
    payload = event.dict()
    payload["timestamp"] = int(time.time() * 1000)
    payload["origin"] = "v5_rest_webhook"

    dispatched = await manager.broadcast_to_streamer(event.streamer, payload)
    return {
        "status": "dispatched",
        "streamer": event.streamer,
        "clients_reached": dispatched,
        "payload": payload
    }

@app.post("/api/v1/stress")
async def trigger_stress_test(test: StressTestPayload):
    """
    Gera um burst de tráfego simulando uma raid massiva de live para testes de estresse
    """
    async def run_stress():
        import random
        mock_users = ["@speedy", "@live_pro", "@v5_whale", "@cyber_fan", "@dark_streamer", "@neon_gamer"]
        for i in range(test.count):
            is_team_a = random.random() < test.teamA_ratio
            team = "A" if is_team_a else "B"
            user = random.choice(mock_users)
            
            # 10% de chance de ser um super presente se habilitado
            is_gift = test.include_gifts and (random.random() < 0.12)
            
            if is_gift:
                payload = {
                    "type": "gift",
                    "giftName": "Rosa" if random.random() < 0.8 else "Leao",
                    "value": 1 if random.random() < 0.8 else 500,
                    "weight": 10 if random.random() < 0.8 else 100,
                    "team": team,
                    "user": user,
                    "streamer": test.streamer,
                    "timestamp": int(time.time() * 1000),
                    "origin": "v5_stress_bot"
                }
            else:
                payload = {
                    "type": "comment",
                    "comment": "1" if team == "A" else "2",
                    "team": team,
                    "weight": 1,
                    "user": user,
                    "streamer": test.streamer,
                    "timestamp": int(time.time() * 1000),
                    "origin": "v5_stress_bot"
                }
            
            await manager.broadcast_to_streamer(test.streamer, payload)
            if test.delay_ms > 0:
                await asyncio.sleep(test.delay_ms / 1000.0)

    asyncio.create_task(run_stress())
    return {
        "status": "stress_test_initiated",
        "streamer": test.streamer,
        "total_events": test.count,
        "estimated_duration_sec": (test.count * test.delay_ms) / 1000.0
    }

# =============================================================================
# ENDPOINT WEBSOCKET
# =============================================================================
@app.websocket("/ws/live/{streamer_token}")
async def websocket_live_endpoint(websocket: WebSocket, streamer_token: str):
    await manager.connect(websocket, streamer_token)
    try:
        while True:
            # Escuta dados enviados pelo próprio cliente (Browser Source ou leitor local)
            data_text = await websocket.receive_text()
            try:
                data = json.loads(data_text)
                # Se for um ping, responde com pong imediatamente
                if data.get("type") == "PING":
                    await websocket.send_text(json.dumps({
                        "type": "PONG",
                        "timestamp": int(time.time() * 1000)
                    }))
                elif data.get("type") in ["comment", "gift", "like", "vote", "action"]:
                    # Repassa o evento para os demais clientes da mesma sala (Broadcast)
                    data["streamer"] = streamer_token
                    data["timestamp"] = int(time.time() * 1000)
                    await manager.broadcast_to_streamer(streamer_token, data)
            except json.JSONDecodeError:
                pass
    except WebSocketDisconnect:
        manager.disconnect(websocket, streamer_token)
    except Exception:
        manager.disconnect(websocket, streamer_token)

if __name__ == "__main__":
    print("⚡ [V5 LIVE BRIDGE] Inicializando Servidor WebSocket na porta :3014...")
    uvicorn.run(app, host="0.0.0.0", port=3014, log_level="warning")
