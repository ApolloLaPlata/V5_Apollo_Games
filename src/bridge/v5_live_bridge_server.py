"""
V5 LIVE WEBSOCKET BRIDGE SERVER & TOKEN LICENSE MANAGER
Holding V5 Apollo — Capitania V5 Games (:3014)
Infraestrutura de Rede Soberana para Injeção Remota de Comandos e Presentes no OBS Studio e V5 Broadcaster
"""

import asyncio
import json
import os
import time
import sys
import uuid
from datetime import datetime, timedelta

# Blindagem contra CP1252 do console Windows
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

from typing import Dict, Set, Optional, Any
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

app = FastAPI(
    title="V5 Live WebSocket Bridge & License Server",
    description="Ponte de Baixa Latência (<5ms) para Injeção de Comentários, Presentes e Gestão de Licenças de Jogos de Live",
    version="1.1.0"
)

# Habilitar CORS irrestrito para OBS Browser Source, WebViews e Localhost
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

LICENSES_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "streamer_licenses.json")

# =============================================================================
# GERENCIADOR DE LICENÇAS E TOKENS DE STREAMER
# =============================================================================
class LicenseManager:
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.licenses: Dict[str, dict] = {}
        self.load()

    def load(self):
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.licenses = data.get("licenses", {})
            except Exception as e:
                print(f"[WARN] Erro ao ler licenses: {e}")
                self.licenses = {}
        else:
            self.licenses = {
                "V5-HOLDING-SOVEREIGN-MASTER": {
                    "plan": "LIFETIME_SOVEREIGN",
                    "holder": "Holding V5 Apollo Master",
                    "status": "ACTIVE",
                    "max_concurrent_streams": 999,
                    "allowed_cartridges": ["*"],
                    "created_at": "2026-11-01T00:00:00Z",
                    "expires_at": "2099-12-31T23:59:59Z"
                }
            }
            self.save()

    def save(self):
        try:
            os.makedirs(os.path.dirname(self.file_path), exist_ok=True)
            with open(self.file_path, "w", encoding="utf-8") as f:
                json.dump({"licenses": self.licenses}, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[ERROR] Falha ao salvar licenses: {e}")

    def verify_token(self, token: str) -> dict:
        """Valida um token de streamer e retorna status de licenciamento"""
        # Acesso padrão de desenvolvimento / convidado local
        if token in ["streamer_v5", "default", "guest", "localhost"]:
            return {
                "valid": True,
                "plan": "DEMO_SANDBOX",
                "holder": "Convidado Local / Sandbox",
                "status": "ACTIVE",
                "allowed_cartridges": ["*"],
                "expires_at": "2099-12-31T23:59:59Z",
                "is_demo": True
            }

        lic = self.licenses.get(token)
        if not lic:
            return {
                "valid": False,
                "reason": "TOKEN_NOT_FOUND",
                "plan": "NONE"
            }

        # Checar status e expiração
        if lic.get("status") != "ACTIVE":
            return {
                "valid": False,
                "reason": f"TOKEN_STATUS_{lic.get('status')}",
                "plan": lic.get("plan")
            }

        expires_at_str = lic.get("expires_at")
        if expires_at_str:
            try:
                expires_at = datetime.fromisoformat(expires_at_str.replace("Z", "+00:00"))
                now = datetime.now(expires_at.tzinfo)
                if now > expires_at:
                    return {
                        "valid": False,
                        "reason": "TOKEN_EXPIRED",
                        "plan": lic.get("plan"),
                        "expired_at": expires_at_str
                    }
            except Exception:
                pass

        return {
            "valid": True,
            "plan": lic.get("plan", "UNKNOWN"),
            "holder": lic.get("holder", "Streamer"),
            "status": "ACTIVE",
            "allowed_cartridges": lic.get("allowed_cartridges", ["*"]),
            "expires_at": lic.get("expires_at"),
            "is_demo": False
        }

    def generate_license(self, plan: str, holder: str, duration_hours: int = 24) -> dict:
        """Gera uma nova licença tokenizada após compra/aluguel"""
        prefix = "PASS-24H" if plan == "PASS_24H" else ("PRO" if plan == "PRO_MONTHLY" else "LIFE")
        token = f"{prefix}-{uuid.uuid4().hex[:8].upper()}-{int(time.time())}"
        
        created_at = datetime.utcnow()
        expires_at = created_at + timedelta(hours=duration_hours)
        
        entry = {
            "plan": plan,
            "holder": holder,
            "status": "ACTIVE",
            "max_concurrent_streams": 1 if plan == "PASS_24H" else 5,
            "allowed_cartridges": ["*"],
            "created_at": created_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "expires_at": expires_at.strftime("%Y-%m-%dT%H:%M:%SZ")
        }
        self.licenses[token] = entry
        self.save()
        return {"token": token, **entry}

license_mgr = LicenseManager(LICENSES_FILE)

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

class GenerateLicensePayload(BaseModel):
    plan: str = Field(default="PASS_24H", description="PASS_24H, PRO_MONTHLY, LIFETIME_WHITELABEL")
    holder: str = Field(default="Streamer V5", description="Nome ou canal do streamer")
    duration_hours: int = Field(default=24, description="Validade da licença em horas")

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
        
        # Verificar licença associada ao token
        lic_info = license_mgr.verify_token(streamer)

        # Enviar mensagem de boas-vindas / handshake com dados de licença
        welcome_msg = {
            "type": "BRIDGE_CONNECTED",
            "streamer": streamer,
            "clients_in_room": len(self.rooms[streamer]),
            "license": lic_info,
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
        "service": "V5 Live WebSocket Bridge & License Server",
        "port": 3014,
        "uptime_seconds": uptime_sec,
        "active_rooms": active_rooms,
        "active_clients": active_clients,
        "total_dispatched": manager.total_messages_dispatched,
        "total_licenses_registered": len(license_mgr.licenses),
        "rooms": {room: len(clients) for room, clients in manager.rooms.items()}
    }

@app.get("/api/v1/license/verify")
def verify_license(token: str = Query(..., description="Token de streamer a verificar")):
    return license_mgr.verify_token(token)

@app.get("/api/v1/license/plans")
def list_license_plans():
    return {
        "plans": [
            {
                "id": "PASS_24H",
                "name": "Passe Live 24h",
                "price_brl": 19.90,
                "price_usdt": 4.00,
                "duration_hours": 24,
                "features": ["1 Live Simultânea", "Acesso aos 42 Cartuchos", "WebSocket <4ms", "Zero Logotipo"]
            },
            {
                "id": "PRO_MONTHLY",
                "name": "Streamer Pro Mensal",
                "price_brl": 79.90,
                "price_usdt": 15.00,
                "duration_hours": 720,
                "features": ["5 Lives Simultâneas", "Catálogo Completo + Franquia Roxingo", "Cockpit Personalizado", "Prioridade no Bridge"]
            },
            {
                "id": "LIFETIME_WHITELABEL",
                "name": "Licença Vitalícia Whitelabel",
                "price_brl": 299.00,
                "price_usdt": 60.00,
                "duration_hours": 876000,
                "features": ["Acesso Perpétuo", "Direito de Revenda", "Código-Fonte Completo", "Suporte VIP Colmeia"]
            }
        ]
    }

@app.post("/api/v1/license/generate")
def create_license(payload: GenerateLicensePayload):
    duration = payload.duration_hours
    if payload.plan == "PRO_MONTHLY" and duration == 24:
        duration = 720
    elif payload.plan == "LIFETIME_WHITELABEL" and duration == 24:
        duration = 876000
    
    return license_mgr.generate_license(
        plan=payload.plan,
        holder=payload.holder,
        duration_hours=duration
    )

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
    print("⚡ [V5 LIVE BRIDGE & LICENSE] Inicializando Servidor WebSocket na porta :3014...")
    uvicorn.run(app, host="0.0.0.0", port=3014, log_level="warning")
