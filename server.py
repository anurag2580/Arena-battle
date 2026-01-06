import uvicorn
import socketio
import time
import asyncio
import sqlite3
import hashlib
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# --- DATABASE SETUP ---
DB_NAME = "game.db"

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password_hash TEXT)''')
        c.execute('''CREATE TABLE IF NOT EXISTS match_history (id INTEGER PRIMARY KEY AUTOINCREMENT, winner_name TEXT, timestamp DATETIME DEFAULT CURRENT_TIMESTAMP)''')
        conn.commit()

init_db()

# --- AUTH HELPERS ---
def hash_password(password: str):
    return hashlib.sha256(password.encode()).hexdigest()

class UserAuth(BaseModel):
    username: str
    password: str

# --- APP SETUP ---
sio = socketio.AsyncServer(async_mode='asgi', cors_allowed_origins='*')
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

socket_app = socketio.ASGIApp(sio, app)

# --- GAME CONFIG ---
ATTACK_COOLDOWN = 0.8
BLOCK_COOLDOWN = 1.0  # Cannot spam block
BASE_DAMAGE = 10
CHIP_DAMAGE = 2       # Damage taken while blocking

players = {"p1": None, "p2": None}

initial_state = {
    "p1": {"id": "p1", "username": "Waiting...", "health": 100, "status": "idle", "last_action": 0},
    "p2": {"id": "p2", "username": "Waiting...", "health": 100, "status": "idle", "last_action": 0},
}
game_state = initial_state.copy()

def reset_round_stats():
    game_state["p1"]["health"] = 100
    game_state["p1"]["status"] = "idle"
    game_state["p2"]["health"] = 100
    game_state["p2"]["status"] = "idle"

# --- HTTP ENDPOINTS ---
@app.post("/register")
def register(user: UserAuth):
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        try:
            c.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)", (user.username, hash_password(user.password)))
            conn.commit()
            return {"msg": "User created!"}
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=400, detail="Username already exists")

@app.post("/login")
def login(user: UserAuth):
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        c.execute("SELECT password_hash FROM users WHERE username = ?", (user.username,))
        row = c.fetchone()
        if row and row[0] == hash_password(user.password):
            return {"msg": "Login successful", "username": user.username}
        else:
            raise HTTPException(status_code=401, detail="Invalid credentials")

@app.get("/stats")
def get_stats():
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        c.execute("SELECT winner_name, COUNT(*) as wins FROM match_history GROUP BY winner_name ORDER BY wins DESC")
        return {"leaderboard": c.fetchall()}

# --- SOCKET EVENTS ---
@sio.event
async def connect(sid, environ, auth):
    username = auth.get("username") if auth else "Guest"
    if players["p1"] is None:
        players["p1"] = {"sid": sid, "username": username}
        game_state["p1"]["username"] = username
    elif players["p2"] is None:
        players["p2"] = {"sid": sid, "username": username}
        game_state["p2"]["username"] = username
    else:
        return False
    await sio.emit("update_state", game_state)
    if players["p1"] and players["p2"]:
        await sio.emit("game_start", {"state": game_state})

@sio.event
async def disconnect(sid):
    global players, game_state
    leaver = None
    if players["p1"] and players["p1"]["sid"] == sid: leaver = "p1"
    if players["p2"] and players["p2"]["sid"] == sid: leaver = "p2"

    if leaver:
        players = {"p1": None, "p2": None}
        game_state = initial_state.copy()
        await sio.emit("game_reset", {"msg": "Player disconnected."})

@sio.event
async def action(sid, data):
    actor_role = None
    if players["p1"] and players["p1"]["sid"] == sid: actor_role = "p1"
    elif players["p2"] and players["p2"]["sid"] == sid: actor_role = "p2"
    
    if not actor_role: return 
    
    target_role = "p2" if actor_role == "p1" else "p1"
    move_type = data.get("type")
    current_time = time.time()

    # COOLDOWN CHECK
    if current_time - game_state[actor_role]["last_action"] < ATTACK_COOLDOWN:
        return 

    if move_type == "attack":
        game_state[actor_role]["last_action"] = current_time
        game_state[actor_role]["status"] = "attacking"
        
        # DAMAGE CALCULATION (Check if target is blocking)
        damage = BASE_DAMAGE
        if game_state[target_role]["status"] == "blocking":
            damage = CHIP_DAMAGE # Reduced damage
        
        new_health = game_state[target_role]["health"] - damage
        game_state[target_role]["health"] = max(0, new_health)
        
        # Only play "hit" animation if they weren't blocking
        if game_state[target_role]["status"] != "blocking":
            game_state[target_role]["status"] = "hit"

        await sio.emit("update_state", game_state)

        # WIN CHECK
        if game_state[target_role]["health"] <= 0:
            winner_name = players[actor_role]["username"]
            with sqlite3.connect(DB_NAME) as conn:
                conn.execute("INSERT INTO match_history (winner_name) VALUES (?)", (winner_name,))
                conn.commit()

            await sio.emit("game_over", {"winner": winner_name})
            await asyncio.sleep(3)
            reset_round_stats()
            await sio.emit("game_start", {"state": game_state})

    elif move_type == "defend":
        game_state[actor_role]["status"] = "blocking"
        game_state[actor_role]["last_action"] = current_time # Defense also has a small cooldown to prevent toggle spam
        await sio.emit("update_state", game_state)

    elif move_type == "stop":
        # Return to idle
        game_state[actor_role]["status"] = "idle"
        await sio.emit("update_state", game_state)

if __name__ == "__main__":
    uvicorn.run("server:socket_app", host="127.0.0.1", port=8000, reload=True)