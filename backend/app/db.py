from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.config import get_settings

settings = get_settings()

engine = create_engine(settings.DATABASE_URL, echo=settings.DEBUG)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


# Preload all models so FK resolution works in scripts and migrations
from app.models.tenant import Tenant  # noqa: F401, E402
from app.models.user import User, ProjectMember  # noqa: F401, E402
from app.models.project import Project  # noqa: F401, E402
from app.models.model_endpoint import ModelEndpoint  # noqa: F401, E402
from app.models.judge_model import JudgeModel  # noqa: F401, E402
from app.models.dataset import Dataset, DatasetVersion  # noqa: F401, E402
from app.models.evaluation import EvaluationConfig, EvaluationRun, SampleResult  # noqa: F401, E402
from app.models.settings import PlatformSettings  # noqa: F401, E402


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_session():
    """Create independent DB session for use in evaluation runner threads."""
    engine = create_engine(settings.DATABASE_URL, echo=False)
    Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = Session()
    return session
