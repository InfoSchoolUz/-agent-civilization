# AGENT CIVILIZATION — MVP 0.3

Браузерда 3D кўриниш ва серверда 1 000 та соддалаштирилган агент симуляцияси. Агентлар алгоритм асосида ишлайди, тил модели ва ташқи AI API калити талаб қилинмайди.

## Имкониятлар
- Бошида 1 000 исмли агент (кўпи билан 1 200), 8 касб.
- 7 бино: ҳокимият, ферма, завод, мактаб, шифохона, бозор, уйлар.
- Исм бўйича қидириш ёки нуқтани босиб агент маълумотини кўриш.
- Пауза ва 1x–20x тезлик (сайтдаги парол майдони орқали).
- Ҳолат ҳар 30 циклда `data/world.db` га сақланади.

## Симуляция қоидалари
- Агент ишга боради; оч қолса бозорга, чарчаса уйга боради.
- Фермерлар фермада ўз ҳосилидан ейди.
- Омборни фақат фермада ишлаётган фермерлар тўлдиради (чегара 6 000).
- Овқат тугаса саломатлик пасаяди, 0 бўлса агент вафот этади. 70 ёшдан кейин кексаликдан вафот этиш эҳтимоли бор.
- Омборда 2 000 дан кўп овқат бўлса, вақти-вақти билан янги аъзо (18 ёш) қўшилади.
- 0.2 даги сақланган дунё 0.3 да қайтадан яратилади.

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
| GET | `/api/agent/{id}` | битта агент |
| GET | `/api/agents?q=` | исм бўйича қидириш |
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
Оила, пул иқтисодиёти, табиий офатлар таъсири, тил моделли агентлар. Rate limit йўқ.
