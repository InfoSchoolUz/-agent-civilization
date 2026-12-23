import asyncio
import hmac
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.simulation import WorldSimulation

world = WorldSimulation()

async def simulation_loop():
    while True:
        try:
            world.step()
        except Exception:
            logging.exception("Simulyatsiya qadamida xatolik")
        await asyncio.sleep(1)

@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(simulation_loop())
    yield
    task.cancel()
    world.save()

app = FastAPI(title="AGENT CIVILIZATION MVP 0.3", version="0.3.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")

app.add_middleware(GZipMiddleware, minimum_size=1000)

class ControlRequest(BaseModel):
    action: str | None = None
    time_scale: int | None = None

@app.get("/", response_class=HTMLResponse)
def home():
    with open("static/index.html", "r", encoding="utf-8") as f:
        return f.read()

@app.get("/api/health")
def health():
    return {"status": "ok", "project": "AGENT CIVILIZATION", "version": "0.3.0"}

@app.get("/api/state")
def state():
    return world.snapshot()

@app.get("/api/stats")
def stats():
    return world.stats()

@app.get("/api/agent/{agent_id}")
def agent(agent_id: int):
    found = world.agent(agent_id)
    if not found:
        raise HTTPException(status_code=404, detail="Агент топилмади")
    return found

@app.get("/api/agents")
def agents(q: str = ""):
    return world.search(q)

@app.post("/api/control")
def control(req: ControlRequest, x_admin_token: str = Header(default="")):
    token = os.getenv("ADMIN_TOKEN", "")
    if not token or not hmac.compare_digest(x_admin_token.encode(), token.encode()):
        raise HTTPException(status_code=401, detail="Admin paroli noto‘g‘ri")
    if req.action not in (None, "pause", "resume"):
        raise HTTPException(status_code=400, detail="action pause yoki resume bo‘lishi kerak")
    return world.control(req.action, req.time_scale)
