from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_settings

settings = get_settings()

app = FastAPI(title=settings.APP_NAME, version=settings.APP_VERSION)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    """Recover from server restart: mark running evaluations as failed."""
    from app.db import SessionLocal
    from app.models.evaluation import EvaluationRun

    db = SessionLocal()
    try:
        running = db.query(EvaluationRun).filter(
            EvaluationRun.status.in_(["running", "pending"])
        ).all()
        for run in running:
            run.status = "failed"
            run.error_message = "Server restarted during execution"
        db.commit()
    finally:
        db.close()


@app.get("/api/health")
def health_check():
    return {"status": "ok", "version": settings.APP_VERSION}


# Register routers
from app.api import auth, tenants, projects, models, judge_models, datasets, eval_configs, evaluations, admin, users  # noqa: E402

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(tenants.router, prefix="/api/tenants", tags=["tenants"])
app.include_router(projects.router, prefix="/api/projects", tags=["projects"])
app.include_router(models.router, prefix="/api/models", tags=["models"])
app.include_router(judge_models.router, prefix="/api/judge-models", tags=["judge-models"])
app.include_router(datasets.router, prefix="/api/datasets", tags=["datasets"])
app.include_router(eval_configs.router, prefix="/api/eval-configs", tags=["eval-configs"])
app.include_router(evaluations.router, prefix="/api/evaluations", tags=["evaluations"])
app.include_router(admin.router, prefix="/api/admin", tags=["admin"])
app.include_router(users.router, prefix="/api/users", tags=["users"])
