# IPSA-Eval

Multi-tenant LLM application evaluation platform. Run automated evaluations against your LLM endpoints using DeepEval metrics, with judge model scoring, Langfuse tracing, and a React dashboard.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | FastAPI, SQLAlchemy 2.0, Alembic, Python 3.11+ |
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, shadcn/ui |
| Database | PostgreSQL 16 |
| Object Storage | MinIO |
| Eval Framework | DeepEval |
| Tracing | Langfuse |

## Prerequisites

- Python 3.11+
- Node.js 20+
- [Podman](https://podman.io/) + [podman-compose](https://github.com/containers/podman-compose) (or Docker)
- [uv](https://docs.astral.sh/uv/) (recommended) or pip

## Quick Start (Docker Compose)

The fastest way to get everything running:

```bash
# Clone and enter the project
git clone <repo-url> && cd ipsa-eval

# Copy environment file and edit secrets
cp .env.example .env
# Edit .env: set JWT_SECRET_KEY and ENCRYPTION_KEY

# Start all services
docker compose up --build

# Backend API:  http://localhost:8000
# Frontend UI:  http://localhost:3000
# MinIO Console: http://localhost:9001 (minioadmin / minioadmin)
```

## Local Development

Run backend and frontend separately for hot-reload during development.

### 1. Start Infrastructure

Start PostgreSQL and MinIO with Podman (no local installation needed):

```bash
podman-compose -f podman-compose.yml up -d
```

This starts:
- PostgreSQL 16 on `localhost:5432` (user: `ipsa`, password: `ipsa`, database: `ipsa_eval`)
- MinIO on `localhost:9000`, Console on `localhost:9001` (minioadmin / minioadmin)

### 2. Backend Setup

```bash
cd backend

# Create virtual environment with uv
uv venv
source .venv/bin/activate

# Install dependencies
uv pip install -r requirements.txt

# Configure environment
cp ../.env.example .env
```

Edit `backend/.env` with your local settings:

```bash
# Database (matches docker-compose db service)
DATABASE_URL=postgresql+psycopg2://ipsa:ipsa@localhost:5432/ipsa_eval

# MinIO (matches docker-compose minio service)
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_BUCKET=ipsa-eval
MINIO_SECURE=false

# Generate real security keys:
#   JWT_SECRET_KEY:  python -c "import secrets; print(secrets.token_urlsafe(32))"
#   ENCRYPTION_KEY:  python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Then run migrations and start the server:

```bash
# Run database migrations
alembic upgrade head

# Start the dev server
uvicorn app.main:app --reload --port 8000
```

Backend API available at http://localhost:8000, docs at http://localhost:8000/docs.

### 3. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start dev server (proxies /api to localhost:8000)
npm run dev
```

Frontend available at http://localhost:5173.

### 4. Create Initial Admin User

```bash
cd backend
source .venv/bin/activate

python -c "
from app.db import SessionLocal
from app.models.user import User
from passlib.context import CryptContext

pwd_ctx = CryptContext(schemes=['bcrypt'], deprecated='auto')
db = SessionLocal()
user = User(
    email='admin@example.com',
    password_hash=pwd_ctx.hash('admin123'),
    role='platform_admin',
    status='active',
)
db.add(user)
db.commit()
db.close()
print('Admin user created: admin@example.com / admin123')
"
```

## Project Structure

```
ipsa-eval/
├── backend/
│   ├── alembic/              # Database migrations
│   │   └── versions/         # Migration scripts
│   ├── app/
│   │   ├── api/              # FastAPI routers
│   │   │   ├── auth.py       # Login, /me
│   │   │   ├── tenants.py    # Tenant CRUD (admin)
│   │   │   ├── projects.py   # Project CRUD + members
│   │   │   ├── models.py     # Model endpoint CRUD (admin)
│   │   │   ├── judge_models.py
│   │   │   ├── datasets.py   # Dataset CRUD + upload
│   │   │   ├── eval_configs.py
│   │   │   ├── evaluations.py # Run/cancel/metrics/samples
│   │   │   └── admin.py      # Platform settings
│   │   ├── eval/             # Evaluation engine
│   │   │   ├── runner.py     # ThreadPoolExecutor, retry, batch writes
│   │   │   ├── metrics.py    # DeepEval metric builders
│   │   │   └── schema_validation.py
│   │   ├── models/           # SQLAlchemy models
│   │   ├── services/         # MinIO storage service
│   │   ├── utils/            # JWT auth, Fernet crypto
│   │   ├── config.py         # Pydantic Settings
│   │   ├── db.py             # SQLAlchemy engine/session
│   │   └── main.py           # FastAPI app + startup
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/client.ts     # API client with JWT
│   │   ├── components/       # Layout, navigation
│   │   ├── pages/            # 7 page components
│   │   ├── lib/utils.ts      # cn() helper
│   │   ├── App.tsx           # Routes
│   │   └── main.tsx
│   ├── Dockerfile            # Multi-stage build + nginx
│   ├── nginx.conf            # Reverse proxy /api to backend
│   └── package.json
├── docker-compose.yml
└── .env.example
```

## API Overview

| Endpoint | Description |
|----------|-------------|
| `POST /api/auth/login` | Login, returns JWT |
| `GET /api/auth/me` | Current user info |
| `POST/GET /api/tenants` | Tenant management (admin) |
| `CRUD /api/projects` | Project management + members |
| `CRUD /api/models` | Model endpoint management (admin) |
| `CRUD /api/judge-models` | Judge model management (admin) |
| `CRUD /api/datasets` | Dataset management + file upload |
| `CRUD /api/eval-configs` | Evaluation config management |
| `POST /api/evaluations` | Start evaluation run |
| `GET /api/evaluations/:id` | Run status + results |
| `POST /api/evaluations/:id/cancel` | Cancel running evaluation |
| `GET/PUT /api/admin/settings` | Platform settings (Langfuse, etc.) |

Full interactive docs at `/docs` (Swagger UI) when backend is running.

## Configuration

All configuration via environment variables or `.env` file:

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql+psycopg2://ipsa:ipsa@localhost:5432/ipsa_eval` | PostgreSQL connection |
| `JWT_SECRET_KEY` | (required) | JWT signing key |
| `ENCRYPTION_KEY` | (required) | Fernet key for API key encryption |
| `MINIO_ENDPOINT` | `localhost:9000` | MinIO endpoint |
| `MINIO_ACCESS_KEY` | `minioadmin` | MinIO access key |
| `MINIO_SECRET_KEY` | `minioadmin` | MinIO secret key |
| `MINIO_BUCKET` | `ipsa-eval` | MinIO bucket name |
| `MINIO_SECURE` | `false` | Use HTTPS for MinIO |

## License

Private repository.
