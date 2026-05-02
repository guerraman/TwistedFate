"""
Endpoints opcionales para guardar el historial de la sesión.
El frontend puede enviar las manos jugadas y la decisión tomada
para calcular EV acumulado perdido/ganado en la sesión.
"""
from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Optional
import sqlite3, json, uuid
from datetime import datetime

router = APIRouter()

DB_PATH = "advisor_history.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS hand_records (
            id TEXT PRIMARY KEY,
            session_id TEXT,
            timestamp TEXT,
            hand_json TEXT,
            player_held TEXT,
            optimal_held TEXT,
            player_ev REAL,
            optimal_ev REAL,
            ev_loss REAL,
            current_hand TEXT,
            optimal_target TEXT
        )
    """)
    conn.commit()
    conn.close()

init_db()

class SaveHandRequest(BaseModel):
    session_id: str
    hand: List[dict]
    player_held: List[int]
    optimal_held: List[int]
    player_ev: float
    optimal_ev: float
    current_hand: str
    optimal_target: str

@router.post("/history/save")
def save_hand(req: SaveHandRequest):
    ev_loss = round(req.optimal_ev - req.player_ev, 4)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO hand_records VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (str(uuid.uuid4()), req.session_id, datetime.utcnow().isoformat(),
         json.dumps(req.hand), json.dumps(req.player_held),
         json.dumps(req.optimal_held), req.player_ev, req.optimal_ev,
         ev_loss, req.current_hand, req.optimal_target)
    )
    conn.commit()
    conn.close()
    return {"ev_loss": ev_loss, "status": "saved"}

@router.get("/history/{session_id}")
def get_history(session_id: str):
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        "SELECT * FROM hand_records WHERE session_id=? ORDER BY timestamp DESC",
        (session_id,)
    ).fetchall()
    conn.close()
    cols = ["id","session_id","timestamp","hand","player_held","optimal_held",
            "player_ev","optimal_ev","ev_loss","current_hand","optimal_target"]
    records = [dict(zip(cols, r)) for r in rows]
    total_ev_loss = sum(r["ev_loss"] for r in records)
    return {"records": records, "total_ev_loss": round(total_ev_loss, 4), "hands": len(records)}
