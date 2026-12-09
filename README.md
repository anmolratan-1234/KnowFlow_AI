# KnowFlow AI
Multi-tenant enterprise knowledge assistant: Django REST + React + PostgreSQL/pgvector, local Ollama, local sentence-transformers. $0 stack. See `docs/ROADMAP.md` for status and `docs/PRD_ANALYSIS.md` for requirement decisions.

> **Status: Phase 2 (auth + organizations) is written but has never been executed.** Follow "Verify Phase 2" first.

## Prerequisites
Python 3.12, Node 20+ (frontend), PostgreSQL 16 with the pgvector extension, Redis (needed from Phase 3). Easiest: Docker Desktop for Postgres/Redis only. Without Docker, install Postgres + pgvector yourself and create a `knowflow` database/user.

## Backend setup
    cp .env.example .env                    # set SECRET_KEY (any long random string)
    make db                                 # or: docker compose up -d db redis
    cd backend
    python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
    pip install -r requirements/base.txt -r requirements/dev.txt
    set -a; source ../.env; set +a          # Windows: set the variables from .env manually
    python manage.py makemigrations accounts organizations audit   # migrations are NOT committed yet
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver

`requirements/dev.txt` pulls in sentence-transformers (large; only needed from Phase 3). For Phase 2 alone you may install just `base.txt` plus `pytest pytest-django ruff`.

## Verify Phase 2
    cd backend && pytest -v                 # expects 37 tests; needs the Postgres from `make db`
    curl localhost:8000/health/ready/       # {"status":"ok","database":"ok",...}
    open http://localhost:8000/api/v1/docs/ # OpenAPI UI
Manual check: register via `POST /api/v1/auth/register/`, confirm the response has `access` in JSON and a `kf_refresh` HttpOnly cookie, create an organization, then try reading it with a second user (expect 404).

If anything fails, paste the full output into the next chat; the next phase should not start until Phase 2 is green.

## Frontend
    cd frontend && npm install && npm run dev      # http://localhost:5173, proxies /api to :8000
Only the Phase 1 connectivity page exists so far.

## Auth API (Phase 2)
| Endpoint | Notes |
|---|---|
| POST /api/v1/auth/register/, /login/ | Returns `access` + user; sets HttpOnly refresh cookie |
| POST /api/v1/auth/refresh/, /logout/ | Requires header `X-KnowFlow-Client: web` and the cookie |
| GET/PATCH /api/v1/auth/me/ | Profile + active memberships |
| POST /api/v1/auth/password/change/ | Revokes other sessions |
| GET/POST /api/v1/organizations/ | Caller's orgs / create (creator becomes ADMIN) |
| GET /api/v1/organizations/{id}/, /members/ | 404 for non-members; members list needs MANAGER+ |
| POST /api/v1/organizations/{id}/invitations/ | ADMIN; invitee must already be registered |
| PATCH/DELETE /api/v1/memberships/{id}/, POST .../accept/ | Last active ADMIN is protected (409) |

## Free-tier notes
Everything runs locally for $0. Gemini is optional and off by default (Ollama is the default provider). Hosting free tiers (Render sleep, Supabase pause, quotas) will be documented in the deployment phase; verify current terms before deploying.
