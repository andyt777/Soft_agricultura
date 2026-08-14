# TerraMoist — Arhitectură MVP

> Document viu. Orice decizie majoră care contrazice acest fișier trebuie să devină un ADR în `docs/adr/`.

## 1. Principii

1. **Modular monolith**, nu microservicii. Un singur backend FastAPI, împărțit strict pe domenii (`auth`, `farms`, `fields`, `telemetry`, `satellite`, `weather`, `recommendations`). Fiecare domeniu poate fi extras ulterior într-un serviciu separat fără rescriere.
2. **Providerii externi sunt interschimbabili.** Copernicus și meteo sunt ascunse în spatele unor interfețe (`SatelliteProvider`, `WeatherProvider`) cu implementări `mock` și `real`. Demo-ul la fermier nu depinde de disponibilitatea unui API extern.
3. **Datele brute nu se pierd niciodată.** Citirile de senzori, observațiile satelitare și meteo se stochează brut (`raw jsonb`) plus derivate. Modelele ML de mai târziu au nevoie de istoric care nu poate fi reconstituit retroactiv.
4. **Fiecare recomandare este explicabilă și auditabilă.** Se salvează inputurile care au produs decizia și versiunea motorului.
5. **Multi-tenant din prima zi.** Costă puțin acum, este o rescriere completă mai târziu.

## 2. Ce schimb față de propunerea inițială și de ce

| # | Propunerea inițială | Schimbare | Motiv |
|---|---|---|---|
| 1 | `Field` cu geolocație | **PostGIS**, `geometry(Polygon, 4326)` | Suprafața, centroidul, bbox-ul pentru cererea satelitară și intersecțiile se calculează în DB, nu în Python. Fără PostGIS rescrii totul la etapa satelitară. |
| 2 | Model `Sensor` unic | Separat în **`Device`** (ESP32, are cheie API, baterie, firmware) și **`Sensor`** (canal de măsurare: umiditate la 20 cm, temperatură sol) | Un ESP32 are mai mulți senzori. Autentificarea și starea de conectivitate aparțin plăcii, nu sondei. |
| 3 | `POST /sensors/{id}/readings` cu JWT de utilizator | **Autentificare de device** (cheie API hash-uită, header `X-Device-Key`), ingestie **batch** și **idempotentă** | Nu pui JWT de utilizator pe un ESP32. Idempotența (`UNIQUE(sensor_id, measured_at)`) permite dispozitivului să retrimită bufferul după o cădere de rețea, fără duplicate. |
| 4 | `GET /fields/{id}/satellite-data` calculat la cerere | **Cache-first**: endpointul citește din `satellite_observations`; reîmprospătarea se face printr-un job (`POST .../satellite/refresh`, răspuns `202`) | Un apel Sentinel Hub durează secunde și consumă Processing Units. Nu-l pui pe calea unui request HTTP sincron de UI. |
| 5 | `GET /fields/{id}/irrigation-recommendation` calculat la cerere | Recomandările se **persistă** (`irrigation_recommendations`), GET returnează ultima activă | Trebuie să demonstrezi istoric ("v-am spus acum 3 zile"), să măsori acuratețea și, la finanțare, să arăți trasabilitate. |
| 6 | Utilizator → ferme | **`Organization`** ca tenant, utilizatorii aparțin unei organizații cu rol | O fermă are patron, agronom, inginer. Modelul „1 user = toate datele lui” blochează vânzarea B2B. |
| 7 | Praguri de umiditate în cod | Praguri **per parcelă** (`moisture_threshold_*`) + tabel `crop_types` | Porumbul și via nu au același prag. Fără asta, motorul de reguli nu e vandabil. |
| 8 | `create_all` implicit | **Alembic din prima migrație** | Fără migrații nu poți evolua schema pe un mediu care are deja date de la un fermier real. |
| 9 | — | **Ștergere logică** (`deleted_at`) pentru parcele | Citirile istorice referă parcela; ștergerea fizică distruge seria temporală. |
| 10 | — | Timestamps **`timestamptz`, totul în UTC**, câmp separat `measured_at` vs `ingested_at` | Ora la care senzorul a măsurat ≠ ora la care a ajuns în server. Diferența contează pentru validarea datelor. |
| 11 | Bibliotecă de hărți | **MapLibre GL** (cum ai cerut), nu Leaflet ca în varianta anterioară | Vector tiles, performanță pe multe parcele, straturi raster pentru NDVI mai târziu. |
| 12 | — | Tipurile TypeScript se **generează din OpenAPI** (`openapi-typescript`) | Zero drift între backend și frontend, zero tipuri scrise de mână. |

Ce **nu** schimb: stack-ul (FastAPI + Postgres + React/Vite) e potrivit, iar motorul pe reguli înaintea ML-ului este decizia corectă pentru MVP.

## 3. Arhitectura sistemului

```
┌──────────────┐    HTTPS/JSON     ┌────────────────────────────────────┐
│  Frontend    │ ────────────────▶ │  FastAPI (modular monolith)        │
│ React + Vite │ ◀──────────────── │                                    │
│  MapLibre    │                   │  api/v1  ├ auth                    │
└──────────────┘                   │          ├ farms / fields          │
                                   │          ├ devices / sensors       │
┌──────────────┐  X-Device-Key     │          ├ telemetry (ingest)      │
│ ESP32 + sondă│ ────────────────▶ │          ├ satellite               │
│ (sau simulator)                  │          └ recommendations         │
└──────────────┘                   │                                    │
                                   │  services/  (logică de domeniu)    │
                                   │  providers/ ├ SatelliteProvider    │
                                   │             │   ├ MockProvider     │
                                   │             │   └ CDSEProvider     │
                                   │             └ WeatherProvider      │
                                   └───────┬──────────────┬─────────────┘
                                           │              │
                                   ┌───────▼──────┐  ┌────▼──────────────┐
                                   │ PostgreSQL   │  │ Copernicus CDSE   │
                                   │ + PostGIS    │  │ Open-Meteo        │
                                   └──────────────┘  └───────────────────┘
```

### Integrarea Copernicus (etapa 10)

Endpointurile oficiale, confirmate în documentația CDSE:

- Token OAuth2 (client credentials): `https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token`
- Bază Sentinel Hub: `https://sh.dataspace.copernicus.eu`
- API-urile folosite: **Statistical API** (statistici NDVI/NDMI pe poligonul parcelei, cu `aggregationInterval` de tip `P5D`/`P10D`), **Catalog API** (ce achiziții există), **Process API** (imagine RGB/NDVI pentru hartă).
- Credențialele (`client_id` / `client_secret`) se generează din dashboard-ul Sentinel Hub → *User Settings → OAuth clients*.

Documentație: <https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Statistical.html>

Pentru o parcelă se trimite **poligonul**, nu bbox-ul, iar Statistical API returnează media/deviația pe pixelii valizi — exact ce ne trebuie, fără să descărcăm rastere. Evalscripturile NDVI/NDMI din proiectul anterior se pot reutiliza ca atare, în `backend/app/providers/satellite/evalscripts/`.

## 4. Structura finală a proiectului

```
terramoist/
├── backend/
│   ├── app/
│   │   ├── main.py                 # bootstrap FastAPI
│   │   ├── core/                   # config, logging, securitate, erori
│   │   ├── db/                     # Base, sesiune, tipuri geo
│   │   ├── models/                 # ORM, un fișier per agregat
│   │   ├── schemas/                # Pydantic (I/O API)
│   │   ├── api/
│   │   │   ├── deps.py             # SessionDep, CurrentUserDep, CurrentDeviceDep
│   │   │   └── v1/routes/          # health, auth, farms, fields, devices,
│   │   │                           # telemetry, satellite, recommendations
│   │   ├── services/               # logică de domeniu (fără FastAPI, testabilă)
│   │   │   ├── irrigation/         # motorul de reguli (+ ML mai târziu)
│   │   │   └── simulation/         # generator de citiri
│   │   └── providers/              # integrări externe cu interfață + mock
│   │       ├── satellite/
│   │       └── weather/
│   ├── alembic/                    # migrații
│   ├── tests/
│   ├── Dockerfile
│   └── pyproject.toml
├── frontend/                       # React + TS + Vite (etapa 7)
│   └── src/{api,components,features,hooks,pages,types}
├── iot/
│   └── esp32-soil-moisture/        # PlatformIO (etapa 5)
├── docs/
│   ├── architecture.md             # acest fișier
│   ├── adr/                        # decizii arhitecturale
│   └── api.md
├── scripts/
│   ├── dev.sh
│   └── simulate_readings.py        # etapa 5
├── .env.example
├── docker-compose.yml
└── README.md
```

## 5. Schema bazei de date

Toate tabelele: `id UUID` (PK), `created_at`/`updated_at` `timestamptz`. Excepție: `sensor_readings` folosește `BIGSERIAL` (volum mare, ordonare naturală).

### Tenancy și identitate

**organizations** — `name`, `slug (unique)`, `country`
**users** — `organization_id FK`, `email (unique, lower)`, `password_hash` (Argon2id), `full_name`, `role ENUM(owner|agronomist|viewer)`, `is_active`, `last_login_at`

### Domeniu agricol

**farms** — `organization_id FK`, `name`, `county`, `centroid geometry(Point,4326)`

**fields** — `farm_id FK`, `name`, `code`, `boundary geometry(Polygon,4326) NOT NULL`, `area_ha NUMERIC(10,4)` (calculat la scriere prin `ST_Area(boundary::geography)/10000`), `crop_type_id FK NULL`, `soil_type ENUM(sandy|loam|clay|silt|unknown)`, `root_depth_mm INT`, `moisture_threshold_low NUMERIC`, `moisture_threshold_medium NUMERIC`, `deleted_at`
→ index GiST pe `boundary`; constrângere `ST_IsValid(boundary)`

**crop_types** — `name`, `kc_ini`, `kc_mid`, `kc_end`, `default_root_depth_mm` *(coeficienți FAO-56, pregătiți pentru etapa evapotranspirație)*

### Telemetrie

**devices** — `organization_id FK`, `field_id FK NULL`, `name`, `hardware_id (unique)`, `api_key_hash`, `status ENUM(active|inactive|maintenance)`, `last_seen_at`, `battery_pct`, `firmware_version`

**sensors** — `device_id FK`, `field_id FK`, `kind ENUM(soil_moisture|soil_temperature|air_temperature|air_humidity|rainfall)`, `depth_cm INT NULL`, `unit`, `position geometry(Point,4326) NULL`, `calibration JSONB` (ex. `{"air_value": 3200, "water_value": 1400}`), `is_active`

**sensor_readings** — `sensor_id FK`, `measured_at timestamptz`, `value_raw DOUBLE NULL`, `value DOUBLE` (calibrat, în unitatea senzorului), `quality ENUM(ok|suspect|invalid)`, `source ENUM(device|simulated|manual)`, `ingested_at`
→ `UNIQUE(sensor_id, measured_at)` — idempotență la retrimitere
→ index `(sensor_id, measured_at DESC)`
→ candidat pentru TimescaleDB / partiționare lunară când depășește ~10M rânduri

### Date externe

**satellite_observations** — `field_id FK`, `source ENUM(sentinel-2-l2a|sentinel-1-grd)`, `observed_at`, `ndvi_mean/min/max/stddev`, `ndmi_mean`, `cloud_coverage_pct`, `valid_pixels_pct`, `provider ENUM(mock|cdse)`, `raw JSONB`
→ `UNIQUE(field_id, source, observed_at)`

**weather_observations** — `field_id FK`, `observed_at`, `kind ENUM(observed|forecast)`, `temperature_c`, `precipitation_mm`, `humidity_pct`, `wind_speed_ms`, `et0_mm NULL`, `provider`, `raw JSONB`
→ `UNIQUE(field_id, observed_at, kind, provider)`

### Decizii

**irrigation_recommendations** — `field_id FK`, `generated_at`, `valid_until`, `risk_level ENUM(low|medium|high|critical)`, `recommended_water_mm NUMERIC NULL`, `window_start`, `window_end`, `message TEXT`, `inputs JSONB` (snapshot: umiditate, prag, NDMI, prognoză), `engine_version TEXT`, `status ENUM(active|superseded|acknowledged|dismissed)`, `acknowledged_by FK NULL`, `acknowledged_at`
→ index parțial pe `(field_id) WHERE status = 'active'`

**alerts** — `organization_id FK`, `field_id FK NULL`, `type`, `severity`, `message`, `is_read`, `created_at`

## 6. Roadmap MVP

| Etapă | Conținut | Criteriu de verificare |
|---|---|---|
| **1. Fundație** ✅ | Schelet repo, config, logging, erori, sesiune DB, health, Alembic, Docker | `docker compose up` pornește; `/api/v1/health/ready` întoarce versiunea PostGIS; `pytest` verde |
| **2. Domeniu** | Toate modelele ORM + migrația inițială + seed de dezvoltare | `alembic upgrade head` creează 11 tabele; seed-ul inserează o fermă cu 2 parcele reale |
| **3. Auth** | Argon2, JWT access+refresh, `/auth/register|login|refresh|me`, roluri | Un utilizator nou primește token și vede doar datele organizației lui |
| **4. Ferme & parcele** | CRUD complet, GeoJSON in/out, calcul suprafață, validare poligon | POST cu un poligon GeoJSON returnează `area_ha` corect (verificat față de QGIS) |
| **5. Telemetrie + simulare** | Chei de device, ingestie batch idempotentă, `POST /simulate`, script generator | Scriptul populează 30 de zile de citiri realiste; retrimiterea aceluiași payload nu duplică |
| **6. Motor de irigare** | Reguli + persistare + `POST /recompute` | Parcela sub prag generează recomandare `HIGH` cu mesaj în limba română și `inputs` complet |
| **7. Frontend – schelet** | Vite + TS, rutare, login, layout, TanStack Query, tipuri din OpenAPI | Login funcțional, token păstrat, rută protejată |
| **8. Hartă + Field Details** | MapLibre, desenare/afișare parcelă, grafice istorice | Parcela din DB apare pe hartă; graficul umidității pe 30 de zile se randează |
| **9. Dashboard + alerte** | Contoare, ultimele măsurători, recomandări recente | Dashboard-ul se încarcă din date reale, nu mock-uri de frontend |
| **10. Copernicus** | `SatelliteProvider` + `MockProvider` + `CDSEProvider` (Statistical API), cache, job de refresh | Cu `SATELLITE_PROVIDER=mock` totul merge fără cont; cu credențiale reale apare NDVI real |
| **11. Meteo + ET0** | Open-Meteo, prognoză 7 zile, ET0 FAO-56 intrat în reguli | Recomandarea se schimbă când urmează ploaie |
| **12. Producție** | Imagine multi-stage, CI (lint+test), README, demo dataset, documentație pentru finanțare | Clonă curată → `docker compose up` → demo funcțional în sub 5 minute |

Etapele 1–6 = backend demonstrabil prin `/docs`. Etapele 7–9 = ce vede fermierul. 10–12 = ce diferențiază produsul.
