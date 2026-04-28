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
- [PostgreSQL 16+](https://postgresapp.com/) (e.g. Postgres.app)
- [MinIO](https://min.io/) (`brew install minio/stable/minio`)
- [uv](https://docs.astral.sh/uv/) (recommended) or pip

## Quick Start

```bash
# 1. Start infrastructure (see Local Development for alternatives)
brew services start minio
mkdir -p ~/minio/data
MINIO_ROOT_USER=minioadmin MINIO_ROOT_PASSWORD=minioadmin \
  minio server ~/minio/data --console-address ":9001" &

# PostgreSQL: create role + database
/Applications/Postgres.app/Contents/Versions/latest/bin/psql -h localhost -U postgres <<SQL
CREATE ROLE ipsa LOGIN PASSWORD 'ipsa';
CREATE DATABASE ipsa_eval OWNER ipsa;
SQL

# 2. Backend
cd backend
uv venv && source .venv/bin/activate
uv pip install -r requirements.txt
cp ../.env.example .env    # edit JWT_SECRET_KEY and ENCRYPTION_KEY
alembic upgrade head       # create database tables

# 2a. Create admin user
python -c "
from app.db import SessionLocal
from app.models.user import User
from passlib.context import CryptContext
pwd_ctx = CryptContext(schemes=['bcrypt'], deprecated='auto')
db = SessionLocal()
u = User(email='admin@example.com', password_hash=pwd_ctx.hash('admin123'), role='platform_admin', status='active')
db.add(u); db.commit(); db.close()
print('Admin: admin@example.com / admin123')
"

# 2b. Start backend
uvicorn app.main:app --reload --port 8000 &

# 3. Frontend
cd ../frontend
npm install && npm run dev
```

- Backend API:  http://localhost:8000
- Frontend UI:  http://localhost:5173
- MinIO Console: http://localhost:9001 (minioadmin / minioadmin)

## Local Development

Run backend and frontend separately for hot-reload during development.

### 1. Start Infrastructure

**PostgreSQL** — via Postgres.app:

Start Postgres.app, then create the database:

```bash
/Applications/Postgres.app/Contents/Versions/latest/bin/psql -h localhost -U postgres <<SQL
CREATE ROLE ipsa LOGIN PASSWORD 'ipsa';
CREATE DATABASE ipsa_eval OWNER ipsa;
SQL
```

Or via Homebrew:

```bash
brew install postgresql@16
brew services start postgresql@16
psql -h localhost -U postgres <<SQL
CREATE ROLE ipsa LOGIN PASSWORD 'ipsa';
CREATE DATABASE ipsa_eval OWNER ipsa;
SQL
```

**MinIO** — via Homebrew:

```bash
brew install minio/stable/minio
mkdir -p ~/minio/data
MINIO_ROOT_USER=minioadmin MINIO_ROOT_PASSWORD=minioadmin \
  minio server ~/minio/data --console-address ":9001" &
```

This starts:
- PostgreSQL on `localhost:5432` (user: `ipsa`, password: `ipsa`, database: `ipsa_eval`)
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
# Edit .env: set JWT_SECRET_KEY and ENCRYPTION_KEY
```

环境变量说明 (`backend/.env`)：

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `DATABASE_URL` | `postgresql+psycopg2://ipsa:ipsa@localhost:5432/ipsa_eval` | PostgreSQL 连接串 |
| `MINIO_ENDPOINT` | `localhost:9000` | MinIO 地址 |
| `MINIO_ACCESS_KEY` | `minioadmin` | MinIO 访问密钥 |
| `MINIO_SECRET_KEY` | `minioadmin` | MinIO 秘密密钥 |
| `MINIO_BUCKET` | `ipsa-eval` | MinIO 桶名 |
| `MINIO_SECURE` | `false` | 是否 HTTPS |
| `JWT_SECRET_KEY` | (需生成) | JWT 签名密钥 |
| `ENCRYPTION_KEY` | (需生成) | Fernet 加密密钥 |

生成安全密钥：

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"   # JWT_SECRET_KEY
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"  # ENCRYPTION_KEY
```

### 3. Run Database Migrations

```bash
cd backend
source .venv/bin/activate
alembic upgrade head
```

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

### 5. Start Backend

```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

Backend API available at http://localhost:8000, docs at http://localhost:8000/docs.

### 6. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start dev server (proxies /api to localhost:8000)
npm run dev
```

Frontend available at http://localhost:5173.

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

All configuration via environment variables or `.env` file. Langfuse host/settings are configured in Admin/Platform and read at runtime; env-based Langfuse values are not used by the runtime.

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
