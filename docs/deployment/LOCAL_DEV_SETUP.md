# Staffora — Local Development Setup Guide

## 1. Prerequisites
- **Python 3.12+** and **uv** (`https://docs.astral.sh/uv/`)
- **Node.js 20+** and **npm**
- **Docker & Docker Compose** (optional, for running Redis and containerised services)

---

## 2. Environment Configuration
1. Copy `.env.example` to `.env` at the repository root:
   ```bash
   cp .env.example .env
   ```
2. Never commit `.env` or place production credentials in any file.
3. **Database**: By default, `DATABASE_URL` in `.env.example` contains `REPLACE_*` placeholders. The backend treats `REPLACE_*` values as unconfigured so it can start locally without a live Neon database (`GET /api/v1/health` returns `200 OK`; `GET /api/v1/health/ready` returns `503` with `database: "unconfigured"`).

---

## 3. Ports Summary

| Service | Port | URL |
| :--- | :--- | :--- |
| Frontend (Vite) | `5173` | `http://localhost:5173` |
| Backend (FastAPI) | `8000` | `http://localhost:8000/api/v1/health` |
| OpenAPI Docs | `8000` | `http://localhost:8000/api/v1/docs` |
| Redis | `6379` | `redis://localhost:6379/0` |

---

## 4. Running Without Docker (Local Native)

### Backend
```bash
cd backend
uv sync
uv run uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

---

## 5. Running With Docker Compose
```bash
docker compose up --build
```
Docker Compose starts `redis`, `backend`, and `frontend` with internal service communication (`REDIS_URL=redis://redis:6379/0`) and health checks.
