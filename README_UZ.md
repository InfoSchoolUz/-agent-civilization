# AGENT CIVILIZATION — MVP 0.2

Браузерда 3D кўриниш ва серверда 1 000 та соддалаштирилган агент симуляцияси. Агентлар алгоритм асосида ишлайди, тил модели ва ташқи AI API калити талаб қилинмайди.

## Имкониятлар
- 1 000 агент, 8 касб (ҳар бирида 125 тадан): farmer, builder, engineer, teacher, doctor, merchant, driver, scientist.
- 6 бино: town_hall, farm, factory, school, hospital, market (ҳозирча фақат кўриниш учун).
- Three.js 3D интерфейс: агентлар, бинолар, статистика, воқеалар.
- Пауза, давом эттириш, 1x–20x тезлик (парол билан).
- Ҳолат ҳар 30 циклда SQLite'га (`data/world.db`) сақланади.

## Симуляция қоидалари
Бир цикл тахминан 1 сония. Қуйидаги сарфлар тезлик коэффициентига кўпаяди.

- Ҳар циклда агент 0.04 овқат ва 0.025 энергия сарфлайди.
- Ҳар бир фермер умумий омборга 0.4 овқат қўшади. Омбор бошида 5 000, чегараси 20 000.
- Овқати 35 дан паст агент омбордан 30 бирликкача олади.
- Энергияси 40 дан паст, овқати бор агент дам олиб тикланади.
- Овқати тугаган агент тикланмайди ва тезроқ ҳолсизланади.
- Driver ва merchant бошқалардан икки баравар тез юради.
- Воқеалар: ҳар 300 циклда йиғилиш, 900 да кашфиёт, 1800 да ёмғир (ҳозирча фақат хабар).

## Файллар тузилиши
```
app/main.py          FastAPI сервер ва API
app/simulation.py    симуляция мантиғи ва сақлаш
static/index.html    3D интерфейс
requirements.txt     Python кутубхоналари
Dockerfile           контейнер
render.yaml          Render созламаси
```

## Локал ишга тушириш
Python 3.11+ керак. Буйруқларни лойиҳа папкасида бажаринг.

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

Админ паролини ўрнатинг (фақат лотин ҳарфлари ва рақамлар):

```bash
# Windows CMD:
set ADMIN_TOKEN=parolingiz
# Windows PowerShell:
$env:ADMIN_TOKEN="parolingiz"
# macOS/Linux:
export ADMIN_TOKEN=parolingiz
```

Серверни ишга туширинг:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Браузерда `http://127.0.0.1:8000` ни очинг. Three.js CDN'дан юклангани учун интернет керак.

## Docker
```bash
docker build -t agent-civilization .
docker run --rm -p 10000:10000 -e ADMIN_TOKEN=parolingiz -v agent-world:/app/data agent-civilization
```
Сўнг `http://localhost:10000` ни очинг.

## Render'га жойлаш
1. Файлларни GitHub repository'га юкланг (`render.yaml` илдизда турсин).
2. Render'да New → Web Service танлаб, repository'ни уланг, Runtime: Docker.
3. Health Check Path: `/api/health`.
4. Environment бўлимига `ADMIN_TOKEN` қўшинг. Blueprint орқали жойласангиз, у автоматик яратилади.

Free режимда хизмат фаоллик бўлмаса ухлайди, restart ёки redeploy пайтида SQLite маълумотлари йўқолиши мумкин. Доимий ишлаш учун persistent disk керак.

## API
| Метод | Манзил | Вазифаси |
|---|---|---|
| GET | `/api/health` | сервер ҳолати |
| GET | `/api/state` | агентлар, бинолар, охирги 12 воқеа |
| GET | `/api/stats` | ўртача энергия, овқат, омбор, касблар |
| POST | `/api/control` | пауза, давом, тезлик (`X-Admin-Token` керак) |

Мисол (macOS/Linux):

```bash
curl -X POST http://127.0.0.1:8000/api/control \
  -H "X-Admin-Token: parolingiz" \
  -H "Content-Type: application/json" \
  -d '{"action":"pause"}'
```

`action`: `pause` ёки `resume`. Тезлик учун: `{"time_scale":5}`.

## Хавфсизлик
- `ADMIN_TOKEN` ўрнатилмаса, бошқарув ёпиқ бўлади.
- Ўқиш API'лари (`/api/state`, `/api/stats`) ҳамма учун очиқ.
- Rate limit ҳали йўқ. Интернетда HTTPS орқали ишлатинг.

## Муаммолар ва ечимлар
- **Парол қабул қилинмаяпти:** `ADMIN_TOKEN` сервер ишга тушган терминалда ўрнатилганини текширинг.
- **3D кўринмаяпти:** интернет алоқаси ва браузерда WebGL ёқилганини текширинг.
- **Дунёни қайтадан бошлаш:** серверни тўхтатиб, `data/world.db` ни ўчиринг.

## Ҳозирча йўқ
Ўлим, туғилиш, оила, пул иқтисодиёти, бинолар билан ўзаро алоқа, табиий офатлар таъсири, тил моделли агентлар ва CREATOR AI. Пауза ҳолати ва тезлик қайта ишга туширилганда сақланмайди. Овқат баланси ҳали мосланмаган: омбор жуда тез тўлади.

## Кейинги режа
1. Овқат балансини мослаш.
2. Агентларни эҳтиёжига қараб биноларга юргизиш.
3. Ўлим ва туғилиш.
4. Тил моделини улаш.
