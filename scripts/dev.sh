#!/usr/bin/env bash
# Comenzi uzuale de dezvoltare. Foloseste: ./scripts/dev.sh <comanda>
set -euo pipefail

case "${1:-help}" in
  up)        docker compose up --build ;;
  down)      docker compose down ;;
  reset)     docker compose down -v && docker compose up --build ;;
  logs)      docker compose logs -f api ;;
  migrate)   docker compose exec api alembic upgrade head ;;
  revision)  docker compose exec api alembic revision --autogenerate -m "${2:?mesajul migratiei}" ;;
  test)      docker compose exec api pytest -q ;;
  lint)      docker compose exec api ruff check app tests ;;
  fmt)       docker compose exec api ruff format app tests ;;
  shell)     docker compose exec api bash ;;
  psql)      docker compose exec db psql -U "${POSTGRES_USER:-terramoist}" -d "${POSTGRES_DB:-terramoist}" ;;
  *)         grep -E '^\s+[a-z]+\)' "$0" | sed 's/)//' ;;
esac
