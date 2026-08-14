# API v1 — plan de endpointuri

Prefix: `/api/v1`. Autentificare: `Authorization: Bearer <access_token>`,
cu exceptia ingestiei de telemetrie, care foloseste `X-Device-Key`.

## Sistem (Etapa 1 - implementat)
- `GET /health` — liveness
- `GET /health/ready` — readiness (DB + PostGIS)

## Autentificare (Etapa 3)
- `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `GET /auth/me`

## Ferme si parcele (Etapa 4)
- `GET|POST /farms`, `GET|PUT|DELETE /farms/{id}`
- `GET|POST /fields`, `GET|PUT|DELETE /fields/{id}` (geometrie GeoJSON)
- `GET /fields/{id}/summary` — agregat pentru pagina de detaliu

## Dispozitive si senzori (Etapa 5)
- `GET|POST /devices`, `POST /devices/{id}/rotate-key`
- `GET|POST /sensors`, `GET /sensors/{id}`
- `GET /sensors/{id}/readings?from=&to=&interval=`
- `POST /telemetry/readings` — ingestie batch, `X-Device-Key`, idempotenta
- `POST /sensors/{id}/simulate` — genereaza citiri pentru demo

## Satelit (Etapa 10)
- `GET /fields/{id}/satellite-observations?from=&to=` — din cache
- `POST /fields/{id}/satellite-observations/refresh` — 202, job de reimprospatare

## Recomandari (Etapa 6)
- `GET /fields/{id}/irrigation-recommendation` — ultima activa
- `GET /recommendations?status=active` — pentru dashboard
- `POST /fields/{id}/irrigation-recommendation/recompute`
- `POST /recommendations/{id}/acknowledge`
