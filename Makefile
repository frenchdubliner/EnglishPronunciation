.PHONY: migrate setup setup-backend setup-frontend contract check check-backend check-frontend

setup: setup-backend setup-frontend

setup-backend:
	cd backend && python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'

setup-frontend:
	cd frontend && npm install

# Create or update the development database.
migrate:
	mkdir -p backend/data && cd backend && .venv/bin/alembic upgrade head

# Regenerate contracts/openapi.json and the frontend types from the backend schemas.
contract:
	cd backend && .venv/bin/python -m scripts.export_openapi
	cd frontend && npm run gen:api

# Faster as `make -j2 check`.
check: check-backend check-frontend

check-backend:
	cd backend && .venv/bin/ruff check . && .venv/bin/ruff format --check . && .venv/bin/pytest -q

check-frontend:
	cd frontend && npm run check
