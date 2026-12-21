# Deployment

## Render (public demo)

The repository includes a Render Blueprint, `render.yaml`, with one free web service (Docker) and one free PostgreSQL database.

1. In the [Render dashboard](https://dashboard.render.com), choose **New → Blueprint** and connect this GitHub repository.
2. Render reads `render.yaml`, shows the database and the web service, and asks for nothing else. Click **Apply**.
3. The first build takes a few minutes. When the service is live, open its `onrender.com` address.

On start the container applies the migrations and builds 120 days of fictional history in a few seconds. After that it loads each new day of the market by itself while it is awake.

Every push to `main` deploys again. To deploy only after CI passes, set **Auto-Deploy** to "After CI checks pass" in the service settings.

**Free plan limits**

| Limit | Effect | What to do |
|---|---|---|
| The service sleeps after 15 minutes without visits | The first visit takes about a minute | Nothing: missing days load on start |
| The free database expires after 30 days, then is deleted after a 14-day grace period | The app stops working once it expires | Delete the database in Render, then run **Manual Sync** on the Blueprint to create a new one. The history is rebuilt on start |
| No persistent disk | Run snapshots in `data/` are lost on each deploy | Nothing: they are only for debugging |

The admin endpoints stay disabled because `ADMIN_API_KEY` is not set. To enable them, add the variable in the service's **Environment** page.

## Local

```sh
cp .env.example .env      # set POSTGRES_PASSWORD, and ADMIN_API_KEY if you want the admin endpoints
docker compose up -d --build
```

| Address | What |
|---|---|
| http://localhost:8080 | App |
| http://localhost:8080/docs | API documentation |
| localhost:5440 | PostgreSQL |

All ports listen on 127.0.0.1 only. Change them in `.env`.

### Development

Backend with auto-reload:

```sh
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d app
```

Frontend with hot reload, using Node 24 in `frontend/`: `npm ci`, then `npm run dev` (http://localhost:5173). It sends API calls to the Docker app on `localhost:8080`; set `API_PROXY_TARGET` to use another address.

## Administration

```sh
curl -X POST http://localhost:8080/api/v1/admin/etl/run -H "X-Admin-Api-Key: $ADMIN_API_KEY"
curl -X PUT http://localhost:8080/api/v1/admin/insurance/rates/suv \
  -H "X-Admin-Api-Key: $ADMIN_API_KEY" -H "Content-Type: application/json" \
  -d '{"annual_premium_usd": 600}'
```

Without `ADMIN_API_KEY` these endpoints answer 503.

To rebuild the catalog from scratch locally: `docker compose down -v`, then `docker compose up -d`. This deletes the database, including saved scenarios.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | local database | PostgreSQL address. `postgres://` URLs from hosting providers are accepted |
| `RUN_SCHEDULER` | `true` in the image | Load new market days from inside the app |
| `MARKET_HISTORY_DAYS` | `120` | Days of history built on an empty database |
| `MARKET_PUBLISH_HOUR` | `6` | Hour in Panama when the market publishes |
| `ADMIN_API_KEY` | empty | Enables `/api/v1/admin/*` |
| `CORS_ORIGINS` | `http://localhost:5173` | Other origins allowed to call the API |
| `RATE_LIMIT_PER_MINUTE` | `300` | Requests per minute and client |
