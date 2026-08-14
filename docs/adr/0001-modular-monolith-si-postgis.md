# ADR 0001 — Modular monolith cu PostgreSQL + PostGIS

- Status: acceptat
- Data: 2026-08-14

## Context
TerraMoist trebuie livrat rapid ca MVP demonstrabil unui fermier, dar arhitectura
trebuie sa suporte evolutia catre produs comercial (multi-tenant, ML, scalare).

## Decizie
1. Un singur serviciu backend (FastAPI), organizat pe domenii izolate.
2. PostgreSQL 16 cu PostGIS ca singura baza de date (geometrie + serii temporale).
3. Integrarile externe (Copernicus, meteo) stau in spatele unor interfete cu
   implementare `mock` si implementare reala.

## Consecinte
- Pozitiv: o singura migratie, o singura tranzactie, deploy simplu, cost minim.
- Pozitiv: modul mock permite demo fara cont Copernicus si fara hardware.
- Negativ: la volume mari de telemetrie va fi nevoie de TimescaleDB sau
  partitionare; schema este deja pregatita pentru asta.
- Alternative respinse: microservicii de la inceput (complexitate nejustificata),
  MongoDB (fara suport geospatial + relational adecvat), SQLite (fara PostGIS).
