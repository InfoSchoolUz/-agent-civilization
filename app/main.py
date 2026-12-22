import asyncio
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.simulation import WorldSimulation

world = WorldSimulation()

async def simulation_loop():
    while True:
        world.step()
        await asyncio.sleep(1)

@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(simulation_loop())
    yield
    task.cancel()
    world.save()

app = FastAPI(title="AGENT CIVILIZATION MVP 0.1", version="0.1.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")

class ControlRequest(BaseModel):
    action: str | None = None
    time_scale: int | None = None

@app.get("/", response_class=HTMLResponse)
def home():
    with open("static/index.html", "r", encoding="utf-8") as f:
        return f.read()

@app.get("/api/health")
def health():
    return {"status": "ok", "project": "AGENT CIVILIZATION", "version": "0.1.0"}

@app.get("/api/state")
def state():
    return world.snapshot()

@app.get("/api/stats")
def stats():
    return world.stats()

@app.post("/api/control")
def control(req: ControlRequest):
    if req.action not in (None, "pause", "resume"):
        raise HTTPException(status_code=400, detail="action pause yoki resume bo‘lishi kerak")
    return world.control(req.action, req.time_scale)
