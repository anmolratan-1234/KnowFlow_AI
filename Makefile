.PHONY: up down migrate test lint backend-test frontend-test
up: ; docker compose up --build
down: ; docker compose down
migrate: ; docker compose exec backend python manage.py migrate
backend-test: ; cd backend && pytest
frontend-test: ; cd frontend && npm test
test: backend-test frontend-test
lint: ; cd backend && ruff check . && cd ../frontend && npm run typecheck
migrations: ; cd backend && python manage.py makemigrations accounts organizations audit
db: ; docker compose up -d db redis
