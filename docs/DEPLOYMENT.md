# Deployment

## Local

```sh
cp .env.example .env      # set POSTGRES_PASSWORD, and ADMIN_API_KEY if you want the admin endpoints
docker compose up -d --build
```

The first catalog load starts within a minute and takes about two. Follow it on the Data Pipeline page or with `docker compose logs -f etl`.

| Service | Address |
|---|---|
| App | http://localhost:8080 |
| API documentation | http://localhost:8000/docs |
| PostgreSQL | localhost:5440 |

All ports listen on 127.0.0.1 only. Change them in `.env`.

### Demo without the real source

Stop the scheduler, then load the synthetic catalog into an **empty** database:

```sh
docker compose up -d --build api web
docker compose run --rm --no-deps etl python -m pipelines seed-synthetic
```

The app shows a "synthetic data" notice. Real and synthetic vehicles cannot share a database.

### Development

Backend with auto-reload:

```sh
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d api
```

Frontend with hot reload, using Node 24 in `frontend/`: `npm ci`, then `npm run dev` (http://localhost:5173).

## Administration

```sh
curl -X POST http://localhost:8000/api/v1/admin/etl/run -H "X-Admin-Api-Key: $ADMIN_API_KEY"
curl -X PUT http://localhost:8000/api/v1/admin/insurance/rates/suv \
  -H "X-Admin-Api-Key: $ADMIN_API_KEY" -H "Content-Type: application/json" \
  -d '{"annual_premium_usd": 600}'
```

Without `ADMIN_API_KEY` these endpoints answer 503.

## Production checklist

1. Review the source's terms and, ideally, ask Banco General for permission before publishing a public site with its catalog.
2. Put a TLS reverse proxy (Caddy, Traefik or a cloud load balancer) in front of `web`. Publish nothing else.
3. The API limits requests by the address nginx sees. Behind another proxy, configure nginx's `real_ip` module for that proxy; otherwise all visitors share one limit.
4. Use a strong `POSTGRES_PASSWORD` and `ADMIN_API_KEY` from your platform's secret store.
5. Set `CORS_ORIGINS` to your domain.
6. Back up the `db-data` volume, for example with a daily `pg_dump`. Price history cannot be downloaded again.
7. Alert when `refresh_state` in `GET /api/v1/etl/status` is `failed` or `stale`.

Migrations run automatically before the API starts.
