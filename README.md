# TerraMoist

Platformă de agricultură de precizie: combină date satelitare Copernicus/Sentinel, senzori IoT de umiditate a solului și date meteo pentru a genera recomandări de irigare pe parcelă.

**Stadiu:** Etapa 1 din 12 — fundația backend (vezi [docs/architecture.md](docs/architecture.md)).

---

## Cerințe

- Docker + Docker Compose v2 (`docker compose version` ≥ 2.20)
- Opțional pentru dezvoltare fără Docker: Python 3.11+

## Pornire rapidă

```bash
git clone <repo> terramoist
cd terramoist

# 1. Configurare
cp .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"   # copiază rezultatul în SECRET_KEY
# editează .env: pune o parolă reală la POSTGRES_PASSWORD și aceeași parolă în DATABASE_URL

# 2. Pornire (build + migrații + server)
docker compose up --build
```

Serviciile disponibile:

| URL | Descriere |
|---|---|
| <http://localhost:8000/docs> | Swagger UI |
| <http://localhost:8000/api/v1/health> | Liveness |
| <http://localhost:8000/api/v1/health/ready> | Readiness (DB + PostGIS) |
| `localhost:5432` | PostgreSQL 16 + PostGIS 3.4 |

## Verificarea Etapei 1

```bash
# 1. Aplicația răspunde
curl -s http://localhost:8000/api/v1/health | python -m json.tool
# {"status": "ok", "service": "TerraMoist API", "version": "0.1.0", "env": "local"}

# 2. Baza de date și PostGIS sunt operaționale
curl -s http://localhost:8000/api/v1/health/ready | python -m json.tool
# {"status": "ready", "checks": {"database": "up", "postgis": "3.4.x"}}

# 3. Migrațiile s-au aplicat
docker compose exec api alembic current
# 0001 (head)

# 4. Testele trec
docker compose exec api pytest -q
# 3 passed

# 5. Lint
docker compose exec api ruff check app tests
```

Dacă toate cinci trec, Etapa 1 este validată și putem trece la modelele de date.

## Comenzi uzuale

```bash
./scripts/dev.sh up          # build + pornire
./scripts/dev.sh logs        # log-urile API
./scripts/dev.sh migrate     # alembic upgrade head
./scripts/dev.sh revision "add fields table"
./scripts/dev.sh test
./scripts/dev.sh psql        # consolă SQL
./scripts/dev.sh reset       # ȘTERGE volumul de date și repornește
./scripts/dev.sh down
```

## Dezvoltare fără Docker (opțional)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
# în .env schimbă hostul din "db" în "localhost"
alembic upgrade head
uvicorn app.main:app --reload
```

## Structura repo-ului

```
backend/    API FastAPI, modele, migrații, teste
frontend/   React + TypeScript + Vite (etapa 7)
iot/        Firmware ESP32 (etapa 5)
docs/       Arhitectură și decizii (ADR)
scripts/    Utilitare de dezvoltare
```

## Configurare

Toate setările vin din variabile de mediu — vezi [.env.example](.env.example). Nicio valoare secretă nu este hardcodată în cod, iar `.env` este ignorat de git.

Cheile pentru date satelitare (`CDSE_CLIENT_ID` / `CDSE_CLIENT_SECRET`) sunt **opționale**: cu `SATELLITE_PROVIDER=mock` platforma funcționează integral pe date simulate, ceea ce permite demonstrații fără cont Copernicus și fără senzori instalați.

## Licență

Proprietar — toate drepturile rezervate.
