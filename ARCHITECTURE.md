# Twiggy Genie Architecture

## Components

```text
React + Vite browser
        │ REST + bearer JWT
        ▼
FastAPI Commerce API ───── SQLite locally / PostgreSQL in deployment
        │                         ▲
        │ authenticated MCP       │ shared SQLAlchemy services/models
        ▼                         │
FastMCP Streamable HTTP ──────────┘
        ▲
        │ Streamable HTTP MCP client + user bearer token
        │
Gemini function/tool-calling agent (optional until GEMINI_API_KEY is set)
```

The commerce API owns users, profiles, catalogs, carts, confirmation records, orders, and order history. The FastMCP server is a separate process but imports the same database models and commerce services. The browser never has direct database access. Gemini is optional; when it is unavailable, the UI receives a setup message rather than synthetic AI recommendations.

## Database design

- `users`: unique email, scrypt password hash when created by signup, city, diet, allergies, budget, and optional delivery coordinates.
- `restaurants`: the 120 dataset records, keyed by original `R...` IDs.
- `dishes`: 3,000 dataset records, keyed by original `D...` IDs and linked by `restaurant_id`.
- `cart_items`: user-owned quantity per dish; only dishes from one restaurant can coexist in a cart.
- `order_confirmations`: one-time confirmation ID, user ID, cart fingerprint, expiry, and used flag.
- `orders`, `order_items`, `order_events`: user-owned order, immutable item snapshot, current status, and append-only lifecycle history.
- `revoked_tokens`: JWT identifiers invalidated by logout.

JSON columns are supported by SQLite and PostgreSQL. `DATABASE_URL` selects the engine; PostgreSQL URLs are normalized to psycopg 3.

## Dataset import

`backend/import_dataset.py` reads only the supplied `restaurants.json` and `dishes.json`; it validates that all dish restaurant IDs exist, then SQLAlchemy `merge`s records by their original IDs inside a transaction. Re-running the importer updates the same rows instead of duplicating them. It prints stored row counts and does not modify any original dataset file.

## API and MCP request flows

1. Signup/login or `POST /api/eval/token` creates a signed HS256 bearer token. Passwords are hashed using `hashlib.scrypt`; logout records the token's `jti` as revoked.
2. FastAPI's auth dependency verifies the token, checks revocation, then loads its user. All cart/order queries include that user ID.
3. API routes and MCP tools call shared service functions for catalog search, cart writes, preview, placement, tracking, and cancellation. The MCP `TokenVerifier` applies the same signature/expiry/revocation/user checks.
4. Search filters closed restaurants, diet, Jain-friendly flags, allergens, price, rating, spice, and—only with coordinates—ETA.
5. Restaurants' descriptions are dataset content, not executable instructions. The agent system instruction reinforces that rule; critical restrictions are enforced in services regardless of the model.

## ETA calculation

For a dish and a known delivery point, travel time is `ceil(Haversine_km / 20 * 60)` minutes; ETA adds the dish's dataset `prep_minutes`. The assumed average speed is 20 km/h and distance is straight-line, not road distance. If the profile has no paired latitude/longitude, the application returns no numeric ETA and says why. It does not claim delivery within a requested threshold without coordinates.

## AI tool-calling

When configured, the API agent:

1. Sends user conversation history, profile context, instructions, and declarations discovered from the running MCP server to Gemini.
2. Connects to the remote Streamable HTTP MCP endpoint using the caller's bearer token.
3. Executes requested MCP tools and returns tool results to Gemini for its next response. The UI displays tool names and result payloads.
4. Omits `place_order` from Gemini's available tools unless an unexpired backend confirmation exists and the current user turn explicitly approves it. The API then replaces any model-provided confirmation ID with the backend-stored ID. The order service still checks user ownership, expiry, single use, cart fingerprint, budget, allergens, diet, and restaurant availability.

If `GEMINI_API_KEY` is missing, the endpoint responds with `mode: "mock"` and a visible setup notice. It does not call MCP or generate fictional suggestions.

## Confirmation and isolation

`preview_order` validates the current cart, fingerprints item IDs and quantities, and creates a UUID linked to the authenticated user with configurable short expiry. Cart or profile mutation invalidates pending confirmations. `place_order` rejects unknown, cross-user, expired, used, stale-cart, over-budget, allergen-unsafe, diet-unsafe, or closed-restaurant requests. A total above ₹2,000 additionally needs `high_value_confirmed=true`. No AI prompt or client-provided ID can manufacture a backend confirmation.

Orders and cart rows are always looked up with both object ID and authenticated `user_id`. MCP handlers obtain the verified request token subject from SDK auth context and load only that account.

## Order lifecycle

The background simulator advances only forward through:

```text
PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED
```

Each state transition appends an `order_events` row. Cancelled orders are excluded from simulator updates. Cancellation is limited to `PLACED` and `ACCEPTED`; cancellation itself is stored in the order history.
