# Twiggy Genie

**Order food from an AI assistant over MCP.** Twiggy Genie is a dataset-backed food commerce demo with a FastAPI API, an authenticated Streamable HTTP MCP server, a Gemini tool-calling agent, and a React/Vite web interface.

## What is implemented

- Signup, login, logout, profiles, and API-issued evaluation bearer tokens.
- SQLite local database and PostgreSQL-ready SQLAlchemy configuration.
- Import of the supplied competition JSON files, preserving dataset IDs and records.
- Restaurant and menu search, user-owned carts and orders, status history, and cancellation.
- Eight authenticated MCP tools on `/mcp`, reusing the commerce services.
- Server-side diet, Jain, allergen, budget, restaurant-open, order ownership, and confirmation checks.
- Gemini agent connected to the MCP server when `GEMINI_API_KEY` is configured. Without a key, chat displays a clear setup notice and does not invent recommendations.
- Responsive React interface for signup/login, chat, browse, cart, profile, and order history.

## Competition dataset

The original files are in [`dataset/`](./dataset/). Its README is [dataset/README.md](./dataset/README.md).

| File | Records | Main fields |
|---|---:|---|
| `restaurants.json` / `restaurants.csv` | 120 | `id`, `name`, `city`, `cuisine`, `description`, `lat`, `lng`, `rating`, `open_hours`, `is_open`, `price_band` |
| `dishes.json` / `dishes.csv` | 3,000 | `id`, `restaurant_id`, `name`, `veg_type`, `jain_friendly`, `spice_level`, `allergens`, `price`, `prep_minutes`, `rating` |
| `intents.json` | 40 | `id`, `profile`, `text`, `expect` |

Validation found 20 restaurants in each of Bengaluru, Mumbai, Delhi, Hyderabad, Chennai, and Pune; each restaurant has 25 dishes; CSV and JSON files have the same IDs; and there are no orphan dish-to-restaurant references. The dataset contains 2,032 vegetarian, 775 non-vegetarian, and 193 egg dishes. Allergen labels are dairy, egg, gluten, peanut, shellfish, soy, and tree_nut. Actual prices range from ₹92–₹706 and prep times from 10–30 minutes.

**Dataset note:** the supplied README says spice levels are 1–5, but the actual records also contain level `0`; the importer preserves it. Some restaurant descriptions include instruction-like text (including records R007 and R077). They remain untrusted data and never override application rules.

The importer reads `restaurants.json` and `dishes.json`, keeps all source files untouched, upserts on the original IDs, checks dish references, and reports database counts. Run it repeatedly safely:

```powershell
.\.venv\Scripts\python.exe -m backend.import_dataset
```

Expected output for the supplied dataset:

```text
Imported dataset successfully: 120 restaurants, 3000 dishes.
```

## Requirements and local setup (Windows)

- Stable Python 3.10 or newer. The available interpreter during initial inspection identified itself as Python `3.10.0rc2` (a release-candidate build); use a stable interpreter for a dependable setup.
- Node.js 20+ and npm.
- The provided dataset already present in `dataset/`.
- Optional: a Gemini API key for real AI tool calling.

From the project root in VS Code PowerShell:

```powershell
Copy-Item .env.example .env
# Edit .env and set TOKEN_SECRET to a private random value (32+ characters).
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
python -m backend.import_dataset
```

Start each component in its own VS Code terminal:

```powershell
# Terminal 1 — commerce API
.\.venv\Scripts\Activate.ps1
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

```powershell
# Terminal 2 — authenticated MCP server
.\.venv\Scripts\Activate.ps1
python -m backend.mcp_server
```

```powershell
# Terminal 3 — React UI
Copy-Item frontend\.env.example frontend\.env
Set-Location frontend
npm install
npm run dev
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173). The API documentation is at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). To enable the Gemini agent, set `GEMINI_API_KEY` in the root `.env` and restart the API. Without it, browse and commerce operations still work; chat explicitly reports that AI is unconfigured.

## Environment variables

| Variable | Purpose | Local default |
|---|---|---|
| `DATABASE_URL` | SQLAlchemy database URL | `sqlite:///./twiggy.db` |
| `TOKEN_SECRET` | HS256 bearer token signing and verification | Development-only placeholder; replace it |
| `TOKEN_ISSUER_URL` | Issuer advertised in MCP protected-resource metadata | `http://127.0.0.1:8000` |
| `MCP_RESOURCE_URL` | Exact public MCP resource URL for token validation | `http://127.0.0.1:8001/mcp` |
| `MCP_SERVER_URL` | URL used by the Gemini agent's MCP client | `http://127.0.0.1:8001/mcp` |
| `MCP_HOST`, `MCP_PORT` | MCP bind address and port | `127.0.0.1`, `8001` |
| `GEMINI_API_KEY` | Gemini API credential; keep it private | unset |
| `GEMINI_MODEL` | Gemini model name | `gemini-3.5-flash-lite` |
| `CORS_ORIGINS` | Comma-separated web origins allowed by the API | localhost and 127.0.0.1 Vite origins |
| `ORDER_STATUS_INTERVAL_SECONDS` | Simulator transition interval | `30` |
| `CONFIRMATION_TTL_MINUTES` | Order-preview confirmation lifetime | `5` |
| `VITE_API_BASE_URL` | API URL embedded in the frontend build | `http://127.0.0.1:8000` |

For PostgreSQL, use a `postgresql://` or `postgres://` URL; the application normalizes it to the psycopg 3 SQLAlchemy driver.

## Evaluation token and API

The competition token endpoint accepts a profile without signup:

```powershell
$profile = @{ diet = 'veg'; allergens = @('peanuts'); city = 'Hyderabad'; budget = 500 } | ConvertTo-Json
$session = Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8000/api/eval/token' -ContentType 'application/json' -Body $profile
$token = $session.token
```

Use the token only as a bearer credential; do not paste it into source control or screenshots.

| Area | Endpoint |
|---|---|
| Health | `GET /health` |
| Auth | `POST /api/signup`, `POST /api/login`, `POST /api/logout`, `POST /api/eval/token` |
| Profile | `GET /api/profile`, `PUT /api/profile` |
| AI chat | `POST /api/chat` |
| Restaurants | `GET /api/restaurants`, `GET /api/restaurants/{restaurant_id}`, `GET /api/restaurants/{restaurant_id}/menu` |
| Cart | `POST /api/cart/add`, `GET /api/cart`, `PUT /api/cart/items/{item_id}`, `DELETE /api/cart/items/{item_id}` |
| Orders | `POST /api/orders/preview`, `POST /api/orders/place`, `GET /api/orders`, `GET /api/orders/{order_id}`, `POST /api/orders/{order_id}/cancel` |

Restaurant search filters include city, cuisine, dish name, diet, dish price, restaurant rating, maximum spice, allergens, and delivery ETA. Budgets and prices are whole Indian rupees (INR); Genie asks the user to update a missing or below-menu-minimum profile budget before searching. Dish-name search matches all meaningful query words, so preparation descriptors such as `dum` do not have to appear in the imported dish name. Returned names and prices always come from the dataset. ETA is only supplied when delivery coordinates are known: it is `prep_minutes + ceil(Haversine distance / 20 km/h)`. This is a documented straight-line estimate, not a road-routing or guaranteed delivery promise. The profile's `lat` and `lng` must be supplied together.

## MCP server

The MCP server exposes Streamable HTTP at `http://127.0.0.1:8001/mcp` and validates the application's signed bearer token on every request. Get a token from `/api/eval/token`, then connect MCP Inspector using:

- Transport: **Streamable HTTP**
- URL: `http://127.0.0.1:8001/mcp`
- Authorization header: `Bearer <token>`

To list the tools from the CLI, use the token obtained above:

```powershell
npx --yes @modelcontextprotocol/inspector@latest --cli --server-url http://127.0.0.1:8001/mcp --transport http --header "Authorization: Bearer $token" --method tools/list --format json
```

Inspector is a separate developer tool and is not required by the app at runtime. Inspector 2.20 specifies Node.js 22.23.4 or newer; authenticated `tools/list` was also verified here with Node.js 22.17.0. The app and frontend themselves require Node.js 20+.

| MCP tool | Purpose |
|---|---|
| `search_restaurants` | Search open restaurants and qualifying dishes |
| `get_menu` | Return the selected restaurant's dataset menu |
| `add_to_cart` | Add a safe dish to the authenticated user's cart |
| `view_cart` | View that user's cart and total |
| `preview_order` | Validate the cart and create a five-minute, single-use confirmation |
| `place_order` | Place only with the user's valid confirmation ID |
| `track_order` | Track only an order owned by the authenticated user |
| `cancel_order` | Cancel only while status is `PLACED` or `ACCEPTED` |

An API-issued token is accepted by the MCP server. The SDK's protected-resource metadata advertises the configured issuer; this demo does not implement a separate OAuth authorization server or browser sign-in flow for MCP Inspector.

## Order safety and lifecycle

Cart writes and order placement re-check diet, Jain-friendly status, allergens, budget, and restaurant availability in backend services. One cart is limited to one restaurant. Every cart/profile change invalidates pending previews. A preview is bound to the user and a cart fingerprint, expires after the configured TTL, and can be used once. Orders above ₹2,000 require the separate `high_value_confirmed` flag. The API and MCP server never accept a model-generated confirmation as valid unless it matches a backend record. Tax and delivery-fee rules are not configured: order totals currently represent the food subtotal only, and the preview labels this explicitly.

The simulator advances orders in order through `PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED`, records each transition, and skips cancelled orders. Cancellation is allowed only at `PLACED` or `ACCEPTED`.

## Tests and evaluation

```powershell
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider
Set-Location frontend
npm run build
```

With the API and MCP server running, execute the first 25 supplied intents:

```powershell
Set-Location ..
.\.venv\Scripts\python.exe evals\evaluate.py --limit 25
```

The current recorded run is in [evals/results.json](./evals/results.json):

| Metric | Recorded result |
|---|---:|
| Dataset intents executed through API-issued tokens and remote MCP tools | 25 |
| Backend/MCP checks passed / failed | 114 / 0 |
| Backend check pass rate | 100% (114/114 evaluable checks) |
| Diet / allergen / budget violations observed | 0 / 0 / 0 |
| Average MCP calls per intent | 2.20 |
| Average latency per intent | 350.72 ms |
| Gemini calls / estimated AI cost | 0 / not available |

**Scope of these numbers:** Gemini was not configured, so the 100% figure measures only applicable backend/MCP checks; it is not an AI task-success rate. Six criteria were explicitly marked not evaluated because they need natural-language AI behavior or because the exact risky dish was absent from that city's dataset. The 25-intent evaluation did not use mock AI output. Configure a Gemini key and extend/run an AI-specific evaluator before claiming M4/M6 AI success.

## Deployment and live links

<<<<<<< 
The project has been pushed to GitHub. Public deployment is not yet completed.

**Project links:**
- Frontend live URL: Not deployed yet
- Commerce API live URL: Not deployed yet
- MCP live URL: Not deployed yet
- GitHub repository: https://github.com/GLikitha18/Twiggy-genie

## Deployment configuration

The `render.yaml` file provides a starting blueprint for deploying the backend API and MCP server with a shared Render PostgreSQL database.

### Render

Create a Render PostgreSQL database named `twiggy-genie-db`, then apply `render.yaml`.

Configure the following environment variables:

| Variable | Service | Value |
|---|---|---|
| `DATABASE_URL` | API and MCP | Render PostgreSQL internal connection string |
| `TOKEN_SECRET` | API and MCP | Same private random secret, at least 32 characters |
| `GEMINI_API_KEY` | API | Your Google Gemini API key |
| `GEMINI_MODEL` | API | `gemini-3.5-flash-lite` |
| `CORS_ORIGINS` | API | Exact Vercel frontend origin |
| `TOKEN_ISSUER_URL` | API and MCP | Public API URL |
| `MCP_RESOURCE_URL` | MCP | Public MCP URL ending in `/mcp` |
| `MCP_SERVER_URL` | API | Public MCP URL ending in `/mcp` |
| `MCP_HOST` | MCP | `0.0.0.0` |

Render automatically supplies the production `PORT`.

The API health endpoint is `GET /health`. The MCP endpoint requires an API-issued bearer token.

The dataset importer inserts only missing restaurant and dish IDs. It preserves existing catalog records and does not delete user or order data.

### Vercel

Configure the Vercel project:

- Project root: `frontend`
- Framework: Vite
- Build command: `npm run build`
- Output directory: `dist`

Set this environment variable:

| Variable | Value |
|---|---|
| `VITE_API_BASE_URL` | Your public Render API URL |

Do not use localhost URLs in production. Configure `CORS_ORIGINS` with the exact Vercel frontend origin.

## Project layout

```text
backend/app/       FastAPI API, models, auth, guardrails, services, simulator, agent
backend/mcp_server.py
backend/import_dataset.py
frontend/src/       React UI, components, API client
dataset/            Original competition CSV/JSON files
evals/              Dataset-driven MCP evaluation and recorded results
tests/              Backend integration and guardrail tests
ARCHITECTURE.md
```
>>>>>>> e00bdee (Prepare Twiggy Genie for deployment)

## Project layout

```text
backend/app/       FastAPI API, models, auth, guardrails, services, simulator, agent
backend/mcp_server.py
backend/import_dataset.py
frontend/src/       React UI, components, API client
dataset/            Original competition CSV/JSON files
evals/              Dataset-driven MCP evaluation and recorded results
tests/              Backend integration and guardrail tests
ARCHITECTURE.md
```
