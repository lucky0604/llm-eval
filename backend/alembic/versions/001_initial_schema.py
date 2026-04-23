"""initial schema

Revision ID: 001
Revises:
Create Date: 2026-04-23 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Tenants
    op.create_table('tenants',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='active'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )

    # Users
    op.create_table('users',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('tenant_id', sa.UUID(), nullable=True),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('password_hash', sa.String(length=255), nullable=False),
        sa.Column('role', sa.String(length=30), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='active'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_users_email', 'users', ['email'], unique=True)

    # Projects
    op.create_table('projects',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('tenant_id', sa.UUID(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('key', sa.String(length=100), nullable=False),
        sa.Column('description', sa.String(length=1000), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_projects_tenant_project', 'projects', ['tenant_id', 'id'], unique=False)
    op.create_index('ix_projects_key', 'projects', ['key'], unique=True)

    # Project Members
    op.create_table('project_members',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('project_id', sa.UUID(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('role', sa.String(length=20), nullable=False),
        sa.Column('joined_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )

    # Model Endpoints
    op.create_table('model_endpoints',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('base_url', sa.String(length=500), nullable=False),
        sa.Column('model_name', sa.String(length=255), nullable=False),
        sa.Column('api_key', sa.String(length=500), nullable=True),
        sa.Column('provider_type', sa.String(length=30), nullable=False, server_default='openai_compatible'),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='active'),
        sa.Column('description', sa.String(length=1000), nullable=True),
        sa.Column('created_by', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['created_by'], ['users.id']),
        sa.PrimaryKeyConstraint('id')
    )

    # Judge Models
    op.create_table('judge_models',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('base_url', sa.String(length=500), nullable=False),
        sa.Column('model_name', sa.String(length=255), nullable=False),
        sa.Column('api_key', sa.String(length=500), nullable=True),
        sa.Column('provider_type', sa.String(length=30), nullable=False, server_default='openai_compatible'),
        sa.Column('temperature', sa.Float(), nullable=False, server_default='0'),
        sa.Column('max_tokens', sa.Integer(), nullable=False, server_default='1024'),
        sa.Column('timeout', sa.Integer(), nullable=False, server_default='60'),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='active'),
        sa.Column('description', sa.String(length=1000), nullable=True),
        sa.Column('created_by', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['created_by'], ['users.id']),
        sa.PrimaryKeyConstraint('id')
    )

    # Datasets
    op.create_table('datasets',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('tenant_id', sa.UUID(), nullable=False),
        sa.Column('project_id', sa.UUID(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('schema_type', sa.String(length=20), nullable=False),
        sa.Column('latest_version_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id']),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_datasets_tenant_project', 'datasets', ['tenant_id', 'project_id'], unique=False)

    # Dataset Versions
    op.create_table('dataset_versions',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('dataset_id', sa.UUID(), nullable=False),
        sa.Column('version_label', sa.String(length=50), nullable=False),
        sa.Column('file_path', sa.String(length=500), nullable=False),
        sa.Column('row_count', sa.Integer(), nullable=False),
        sa.Column('schema_snapshot', postgresql.JSONB(), nullable=False),
        sa.Column('validation_errors', postgresql.JSONB(), nullable=True),
        sa.Column('created_by', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['dataset_id'], ['datasets.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['created_by'], ['users.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_dataset_versions_dataset', 'dataset_versions', ['dataset_id'], unique=False)

    # Eval Configs
    op.create_table('eval_configs',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('tenant_id', sa.UUID(), nullable=False),
        sa.Column('project_id', sa.UUID(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('target_id', sa.UUID(), nullable=False),
        sa.Column('metrics', postgresql.JSONB(), nullable=False),
        sa.Column('metric_thresholds', postgresql.JSONB(), nullable=False),
        sa.Column('judge_model_id', sa.UUID(), nullable=False),
        sa.Column('concurrency', sa.Integer(), nullable=False, server_default='5'),
        sa.Column('timeout_per_sample', sa.Integer(), nullable=False, server_default='30'),
        sa.Column('created_by', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id']),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['target_id'], ['model_endpoints.id']),
        sa.ForeignKeyConstraint(['judge_model_id'], ['judge_models.id']),
        sa.ForeignKeyConstraint(['created_by'], ['users.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_eval_configs_tenant_project', 'eval_configs', ['tenant_id', 'project_id'], unique=False)

    # Evaluation Runs
    op.create_table('evaluation_runs',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('tenant_id', sa.UUID(), nullable=False),
        sa.Column('project_id', sa.UUID(), nullable=False),
        sa.Column('config_id', sa.UUID(), nullable=False),
        sa.Column('target_id', sa.UUID(), nullable=False),
        sa.Column('dataset_version_id', sa.UUID(), nullable=False),
        sa.Column('judge_model_id', sa.UUID(), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='pending'),
        sa.Column('summary_results', postgresql.JSONB(), nullable=True),
        sa.Column('total_samples', sa.Integer(), nullable=True),
        sa.Column('succeeded_samples', sa.Integer(), nullable=True),
        sa.Column('failed_samples', sa.Integer(), nullable=True),
        sa.Column('error_message', sa.String(length=2000), nullable=True),
        sa.Column('langfuse_trace_ids', postgresql.JSONB(), nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_by', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id']),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['config_id'], ['eval_configs.id']),
        sa.ForeignKeyConstraint(['target_id'], ['model_endpoints.id']),
        sa.ForeignKeyConstraint(['dataset_version_id'], ['dataset_versions.id']),
        sa.ForeignKeyConstraint(['judge_model_id'], ['judge_models.id']),
        sa.ForeignKeyConstraint(['created_by'], ['users.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_eval_runs_tenant_project', 'evaluation_runs', ['tenant_id', 'project_id'], unique=False)
    op.create_index('ix_eval_runs_status_created', 'evaluation_runs', ['status', 'created_at'], unique=False)

    # Sample Results
    op.create_table('sample_results',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('run_id', sa.UUID(), nullable=False),
        sa.Column('sample_index', sa.Integer(), nullable=False),
        sa.Column('input', sa.String(), nullable=False),
        sa.Column('actual_output', sa.String(), nullable=False, server_default=''),
        sa.Column('expected_output', sa.String(), nullable=True),
        sa.Column('retrieval_context', postgresql.JSONB(), nullable=True),
        sa.Column('metric_scores', postgresql.JSONB(), nullable=False),
        sa.Column('judge_reasons', postgresql.JSONB(), nullable=True),
        sa.Column('langfuse_trace_id', sa.String(length=255), nullable=True),
        sa.Column('error', sa.String(length=2000), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['run_id'], ['evaluation_runs.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_sample_results_run', 'sample_results', ['run_id'], unique=False)

    # Platform Settings
    op.create_table('platform_settings',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('langfuse_public_key', sa.String(length=255), nullable=True),
        sa.Column('langfuse_secret_key', sa.String(length=500), nullable=True),
        sa.Column('langfuse_host', sa.String(length=500), nullable=True),
        sa.Column('max_dataset_file_size_mb', sa.Integer(), nullable=False, server_default='100'),
        sa.Column('max_concurrent_evaluations', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    op.drop_table('sample_results')
    op.drop_table('evaluation_runs')
    op.drop_table('eval_configs')
    op.drop_table('dataset_versions')
    op.drop_table('datasets')
    op.drop_table('judge_models')
    op.drop_table('model_endpoints')
    op.drop_table('project_members')
    op.drop_table('projects')
    op.drop_table('users')
    op.drop_table('tenants')
    op.drop_table('platform_settings')
