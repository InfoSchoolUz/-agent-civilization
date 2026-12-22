import json
import math
import random
import sqlite3
import threading
import time
from pathlib import Path

DB_PATH = Path("data/world.db")
WORLD_SIZE = 200.0
AGENT_COUNT = 1000

class WorldSimulation:
    def __init__(self):
        self.lock = threading.RLock()
        self.rng = random.Random(42)
        self.tick = 0
        self.food_stock = 5000.0
        self.paused = False
        self.time_scale = 1
        self.agents = []
        self.buildings = []
        self.events = []
        self.last_saved_tick = -1
        self._init_db()
        self._load_or_create()

    def _connect(self):
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        return sqlite3.connect(DB_PATH)

    def _init_db(self):
        with self._connect() as con:
            con.execute("CREATE TABLE IF NOT EXISTS snapshots (id INTEGER PRIMARY KEY CHECK(id=1), payload TEXT NOT NULL)")
            con.commit()

    def _load_or_create(self):
        with self._connect() as con:
            row = con.execute("SELECT payload FROM snapshots WHERE id=1").fetchone()
        if row:
            try:
                data = json.loads(row[0])
                self.tick = data.get("tick", 0)
                self.food_stock = data.get("food_stock", 5000.0)
                self.agents = data.get("agents", [])
                self.buildings = data.get("buildings", [])
                self.events = data.get("events", [])[-100:]
                if len(self.agents) == AGENT_COUNT:
                    return
            except (ValueError, TypeError):
                pass
        self._create_world()
        self.save()

    def _create_world(self):
        roles = ["farmer", "builder", "engineer", "teacher", "doctor", "merchant", "driver", "scientist"]
        self.agents = []
        for i in range(AGENT_COUNT):
            self.agents.append({
                "id": i + 1,
                "name": f"Agent-{i+1:04d}",
                "role": roles[i % len(roles)],
                "x": self.rng.uniform(-WORLD_SIZE/2, WORLD_SIZE/2),
                "z": self.rng.uniform(-WORLD_SIZE/2, WORLD_SIZE/2),
                "energy": self.rng.uniform(60, 100),
                "food": self.rng.uniform(30, 100),
                "age": self.rng.uniform(18, 55),
                "alive": True,
                "color": i % 8
            })
        self.buildings = []
        for i, kind in enumerate(["town_hall", "farm", "factory", "school", "hospital", "market"]):
            self.buildings.append({
                "id": i + 1, "kind": kind,
                "x": -45 + i * 18, "z": 0,
                "level": 1
            })
        self.events = [{
            "tick": 0,
            "type": "world_created",
            "message": "AGENT CIVILIZATION MVP 0.2 dunyosi yaratildi. 1000 agent faol."
        }]

    def step(self):
        with self.lock:
            if self.paused:
                return
            self.tick += 1
            # Fermerlar umumiy omborga (bozorga) ovqat yetkazadi.
            farmers = sum(a["role"] == "farmer" for a in self.agents)
            self.food_stock = min(20000.0, self.food_stock + farmers * 0.4 * self.time_scale)
            for a in self.agents:
                # Simplified needs and behavior model; not an LLM call per agent.
                a["age"] += 0.00002 * self.time_scale
                a["energy"] = max(0, min(100, a["energy"] - 0.025 * self.time_scale))
                a["food"] = max(0, min(100, a["food"] - 0.04 * self.time_scale))
                if a["food"] < 35:
                    meal = min(30.0, 100 - a["food"], self.food_stock)
                    a["food"] += meal
                    self.food_stock -= meal
                if a["food"] <= 0:
                    # Och agent dam ololmaydi va tezroq holsizlanadi.
                    a["energy"] = max(0, a["energy"] - 0.1 * self.time_scale)
                elif a["energy"] < 40:
                    a["energy"] = min(100, a["energy"] + 0.8 * self.time_scale)
                # Role-weighted movement.
                speed = 0.12 if a["role"] in ("driver", "merchant") else 0.06
                angle = self.rng.random() * math.tau
                a["x"] += math.cos(angle) * speed * self.time_scale
                a["z"] += math.sin(angle) * speed * self.time_scale
                a["x"] = max(-WORLD_SIZE/2, min(WORLD_SIZE/2, a["x"]))
                a["z"] = max(-WORLD_SIZE/2, min(WORLD_SIZE/2, a["z"]))

            if self.tick % 300 == 0:
                self._add_event("community_event", "Shaharchada umumiy jamoat yig‘ilishi bo‘lib o‘tdi.")
            if self.tick % 900 == 0:
                self._add_event("discovery", "Ilmiy guruh yangi tajriba loyihasini boshladi.")
            if self.tick % 1800 == 0:
                self._add_event("weather", "Hududda kuchli yomg‘ir kuzatildi.")
            if self.tick % 30 == 0:
                self.save()

    def _add_event(self, event_type, message):
        self.events.append({"tick": self.tick, "type": event_type, "message": message})
        self.events = self.events[-100:]

    def save(self):
        with self.lock:
            payload = json.dumps({
                "tick": self.tick,
                "food_stock": self.food_stock,
                "agents": self.agents,
                "buildings": self.buildings,
                "events": self.events
            }, ensure_ascii=False)
            with self._connect() as con:
                con.execute(
                    "INSERT INTO snapshots(id,payload) VALUES(1,?) "
                    "ON CONFLICT(id) DO UPDATE SET payload=excluded.payload",
                    (payload,)
                )
                con.commit()
            self.last_saved_tick = self.tick

    def snapshot(self):
        with self.lock:
            return {
                "tick": self.tick,
                "paused": self.paused,
                "time_scale": self.time_scale,
                "world_size": WORLD_SIZE,
                "agents": self.agents,
                "buildings": self.buildings,
                "events": self.events[-12:]
            }

    def stats(self):
        with self.lock:
            roles = {}
            for a in self.agents:
                roles[a["role"]] = roles.get(a["role"], 0) + 1
            avg_energy = sum(a["energy"] for a in self.agents) / max(1, len(self.agents))
            avg_food = sum(a["food"] for a in self.agents) / max(1, len(self.agents))
            return {
                "tick": self.tick,
                "population": len(self.agents),
                "buildings": len(self.buildings),
                "average_energy": round(avg_energy, 1),
                "average_food": round(avg_food, 1),
                "food_stock": round(self.food_stock),
                "roles": roles,
                "paused": self.paused,
                "time_scale": self.time_scale
            }

    def control(self, action=None, time_scale=None):
        with self.lock:
            if action == "pause":
                self.paused = True
            elif action == "resume":
                self.paused = False
            if time_scale is not None:
                self.time_scale = max(1, min(20, int(time_scale)))
            return {"paused": self.paused, "time_scale": self.time_scale}
