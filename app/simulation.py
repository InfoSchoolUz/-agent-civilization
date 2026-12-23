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
MAX_AGENTS = 1200
STOCK_CAP = 6000.0
ROLES = ["farmer", "builder", "engineer", "teacher", "doctor", "merchant", "driver", "scientist"]
WORK = {"farmer": "farm", "builder": "factory", "engineer": "factory", "teacher": "school",
        "doctor": "hospital", "merchant": "market", "driver": "town_hall", "scientist": "school"}
PLACES = {"town_hall": (0, 0), "farm": (-65, 45), "factory": (65, -50), "school": (60, 50),
          "hospital": (0, -70), "market": (0, 65), "house": (-60, -15)}
FIRST = "Азиз Бобур Даврон Жасур Зафар Илҳом Камол Лазиз Мурод Нодир Отабек Равшан Санжар Темур Улуғбек Фаррух Шерзод Ҳасан Алишер Беҳзод Гулнора Дилноза Зилола Камола Лола Мадина Наргиза Нилуфар Севара Умида Феруза Шаҳноза Азиза Барно Дилфуза Малика Нигора Робия Саида Ҳилола".split()
LAST = "Боғбон Дарёбўйи Чинор Тоғли Боғишамол Навбаҳор Гулзор Янгиер Оқсув Кўклам Бўстон Юлдуз Чашма Ойдин Шалола Саҳро Ариқбўйи Тонг Зилол Лочин Бургут Қалдирғоч Майса Ёғду Уфқ Нур Дилшод Оқтош Кўктош Ирмоқ".split()

class WorldSimulation:
    def __init__(self):
        self.lock = threading.RLock()
        self.rng = random.Random(42)
        self.tick = 0
        self.food_stock = 4000.0
        self.paused = False
        self.time_scale = 1
        self.agents = []
        self.buildings = []
        self.events = []
        self.next_id = 1
        self.births = 0
        self.deaths = 0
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
                if data.get("schema") == 3:
                    for key in ("tick", "food_stock", "agents", "buildings", "events", "next_id", "births", "deaths"):
                        setattr(self, key, data[key])
                    return
            except (ValueError, TypeError, KeyError):
                pass
        self._create_world()
        self.save()

    def _new_agent(self, role, x, z, age):
        i = self.next_id - 1
        self.next_id += 1
        cycle = i // (len(FIRST) * len(LAST))
        name = f"{FIRST[i % len(FIRST)]} {LAST[(i // len(FIRST)) % len(LAST)]}"
        if cycle:
            name += f" {cycle + 1}"
        return {"id": i + 1, "name": name, "role": role, "x": x, "z": z,
                "energy": self.rng.uniform(50, 100), "food": self.rng.uniform(40, 100),
                "health": 100.0, "age": age, "task": "work",
                "dx": self.rng.uniform(-11, 11), "dz": self.rng.uniform(-11, 11)}

    def _create_world(self):
        self.next_id = 1
        half = WORLD_SIZE / 2
        self.agents = [self._new_agent(ROLES[i % 8], self.rng.uniform(-half, half),
                       self.rng.uniform(-half, half), self.rng.uniform(18, 60))
                       for i in range(AGENT_COUNT)]
        self.buildings = [{"id": i + 1, "kind": k, "x": x, "z": z}
                          for i, (k, (x, z)) in enumerate(PLACES.items())]
        self.events = []
        self._add_event("world_created", "Дунё яратилди: 1000 агент фаол.")

    def step(self):
        with self.lock:
            if self.paused:
                return
            self.tick += 1
            ts = self.time_scale
            alive = []
            for a in self.agents:
                a["age"] += 0.002 * ts
                a["food"] = max(0, a["food"] - 0.15 * ts)
                a["energy"] = max(0, a["energy"] - 0.2 * ts)
                # Вазифани танлаш: аввал овқат, кейин дам, бўлмаса иш.
                if a["task"] == "work":
                    if a["food"] < 35:
                        a["task"] = "eat"
                    elif a["energy"] < 30:
                        a["task"] = "rest"
                place = ("farm" if a["role"] == "farmer" else "market") if a["task"] == "eat" else "house" if a["task"] == "rest" else WORK[a["role"]]
                px, pz = PLACES[place]
                dx, dz = px + a["dx"] - a["x"], pz + a["dz"] - a["z"]
                dist = math.hypot(dx, dz)
                step = (2.0 if a["role"] in ("driver", "merchant") else 1.2) * ts
                if dist > step:
                    a["x"] += dx / dist * step
                    a["z"] += dz / dist * step
                else:
                    a["x"], a["z"] = px + a["dx"], pz + a["dz"]
                    if a["task"] == "eat":
                        # Фермер ўз ҳосилидан ейди, бошқалар омбордан олади.
                        meal = 100 - a["food"]
                        if a["role"] != "farmer":
                            meal = min(meal, self.food_stock)
                            self.food_stock -= meal
                        a["food"] += meal
                        if a["food"] >= 80:
                            a["task"] = "work"
                    elif a["task"] == "rest":
                        a["energy"] = min(100, a["energy"] + 3 * ts)
                        if a["energy"] >= 90 or a["food"] < 35:
                            a["task"] = "eat" if a["food"] < 35 else "work"
                    elif a["role"] == "farmer":
                        self.food_stock = min(STOCK_CAP, self.food_stock + 4.0 * ts)
                if a["food"] <= 0:
                    a["health"] -= 0.5 * ts
                else:
                    a["health"] = min(100, a["health"] + 0.1 * ts)
                old = a["age"] > 70 and self.rng.random() < 0.002 * ts
                if a["health"] <= 0 or old:
                    self.deaths += 1
                    reason = "кексаликдан" if old else "очликдан"
                    self._add_event("death", f"{a['name']} {reason} вафот этди.")
                else:
                    alive.append(a)
            self.agents = alive
            if len(alive) < MAX_AGENTS and self.food_stock > 2000 and self.rng.random() < 0.04 * ts:
                farmers = sum(a["role"] == "farmer" for a in alive)
                role = "farmer" if farmers < len(alive) / 8 else self.rng.choice(ROLES)
                baby = self._new_agent(role, *PLACES["house"], age=18.0)
                self.agents.append(baby)
                self.births += 1
                self._add_event("birth", f"Янги аъзо қўшилди: {baby['name']}.")
            if self.tick % 30 == 0:
                self.save()

    def _add_event(self, event_type, message):
        self.events.append({"tick": self.tick, "type": event_type, "message": message})
        self.events = self.events[-100:]

    def save(self):
        with self.lock:
            data = {key: getattr(self, key) for key in
                    ("tick", "food_stock", "agents", "buildings", "events", "next_id", "births", "deaths")}
            data["schema"] = 3
            with self._connect() as con:
                con.execute("INSERT INTO snapshots(id,payload) VALUES(1,?) "
                            "ON CONFLICT(id) DO UPDATE SET payload=excluded.payload",
                            (json.dumps(data, ensure_ascii=False),))
                con.commit()
            self.last_saved_tick = self.tick

    def stats(self):
        with self.lock:
            roles = {r: 0 for r in ROLES}
            for a in self.agents:
                roles[a["role"]] += 1
            n = max(1, len(self.agents))
            return {"tick": self.tick, "population": len(self.agents), "buildings": len(self.buildings),
                    "average_energy": round(sum(a["energy"] for a in self.agents) / n, 1),
                    "average_food": round(sum(a["food"] for a in self.agents) / n, 1),
                    "food_stock": round(self.food_stock), "births": self.births, "deaths": self.deaths,
                    "roles": roles, "paused": self.paused, "time_scale": self.time_scale}

    def snapshot(self):
        with self.lock:
            return {**self.stats(), "buildings": self.buildings, "events": self.events[-12:],
                    "agents": [[a["id"], round(a["x"], 1), round(a["z"], 1), ROLES.index(a["role"])]
                               for a in self.agents]}

    def agent(self, agent_id):
        with self.lock:
            return next((dict(a) for a in self.agents if a["id"] == agent_id), None)

    def search(self, q):
        q = q.strip().lower()
        with self.lock:
            return [dict(a) for a in self.agents if q in a["name"].lower()][:8] if q else []

    def control(self, action=None, time_scale=None):
        with self.lock:
            if action == "pause":
                self.paused = True
            elif action == "resume":
                self.paused = False
            if time_scale is not None:
                self.time_scale = max(1, min(20, int(time_scale)))
            return {"paused": self.paused, "time_scale": self.time_scale}
