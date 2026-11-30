from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from .service import SERVICE

app = FastAPI(title="SimpleWoW Web API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class LoginRequest(BaseModel):
    host: str = "wow.reinosdeleyenda.org"
    port: int = 3724
    user: str
    password: str

class SelectRequest(BaseModel):
    session_id: str
    index: int

class ChatRequest(BaseModel):
    session_id: str
    text: str
    type: str = "Guild"
    target: str = ""

class SessionRequest(BaseModel):
    session_id: str

@app.get("/")
def root():
    return {"service": "SimpleWOW", "status": "online"}

@app.post("/connect")
def connect(data: LoginRequest):
    sid = SERVICE.create_session(data.host, data.port, data.user, data.password)
    return {"session_id": sid}

@app.get("/state/{session_id}")
def get_state(session_id: str):
    entry = SERVICE.get(session_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Sesion expirada o no encontrada")
    ui = entry.ui
    return {
        "state": ui.state,
        "error": ui.last_error,
        "characters": ui.characters,
        "chat": list(ui.chat_history),
        "logs": list(ui.logs),
    }

@app.post("/select/character")
def select_character(data: SelectRequest):
    if not SERVICE.select_character(data.session_id, data.index):
        raise HTTPException(status_code=400, detail="No se pudo seleccionar el personaje")
    return {"ok": True}

@app.post("/chat/send")
def send_chat(data: ChatRequest):
    if not SERVICE.send_chat(data.session_id, data.text, data.type, data.target):
        raise HTTPException(status_code=400, detail="Error al enviar mensaje")
    return {"ok": True}

@app.post("/disconnect")
def disconnect(data: SessionRequest):
    SERVICE.disconnect(data.session_id)
    return {"ok": True}
