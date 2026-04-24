import os
import sys

# Ensure backend/ is on sys.path for `app` imports
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context
from app.db import Base
from app.config import get_settings

# Import all models so they register with Base.metadata
from app.models.tenant import Tenant  # noqa: F401
from app.models.user import User, ProjectMember  # noqa: F401
from app.models.project import Project  # noqa: F401
from app.models.model_endpoint import ModelEndpoint  # noqa: F401
from app.models.judge_model import JudgeModel  # noqa: F401
from app.models.dataset import Dataset, DatasetVersion  # noqa: F401
from app.models.evaluation import EvaluationConfig, EvaluationRun, SampleResult  # noqa: F401
from app.models.settings import PlatformSettings  # noqa: F401

config = context.config
config.set_main_option("sqlalchemy.url", get_settings().DATABASE_URL)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline():
    url = config.get_main_option("sqlalchemy.url")
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
