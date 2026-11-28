"""create initial CareerForge schema

Revision ID: 20260824_0001
Revises:
Create Date: 2026-08-24
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

revision: str = "20260824_0001"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def json_type() -> sa.types.TypeEngine:
    return sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def embedding_type() -> sa.types.TypeEngine:
    return sa.JSON().with_variant(Vector(1536), "postgresql")


def timestamp_columns(table: str) -> list[sa.Column]:
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    ]


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "users",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        *timestamp_columns("users"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index("ix_users_created_at", "users", ["created_at"], unique=False)

    op.create_table(
        "resumes",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("user_id", sa.String(36), nullable=True),
        sa.Column("file_name", sa.String(255), nullable=False),
        sa.Column("file_type", sa.String(100), nullable=False),
        sa.Column("file_url", sa.String(500), nullable=True),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("parsed_data", json_type(), nullable=True),
        *timestamp_columns("resumes"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_resumes_user_id", "resumes", ["user_id"], unique=False)
    op.create_index("ix_resumes_created_at", "resumes", ["created_at"], unique=False)

    op.create_table(
        "resume_chunks",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("resume_id", sa.String(36), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("embedding", embedding_type(), nullable=True),
        *timestamp_columns("resume_chunks"),
        sa.ForeignKeyConstraint(["resume_id"], ["resumes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_resume_chunks_resume_id", "resume_chunks", ["resume_id"], unique=False)
    op.create_index("ix_resume_chunks_created_at", "resume_chunks", ["created_at"], unique=False)

    op.create_table(
        "job_descriptions",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("user_id", sa.String(36), nullable=True),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("company", sa.String(160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("parsed_data", json_type(), nullable=True),
        sa.Column("embedding", embedding_type(), nullable=True),
        *timestamp_columns("job_descriptions"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_job_descriptions_user_id", "job_descriptions", ["user_id"], unique=False)
    op.create_index("ix_job_descriptions_created_at", "job_descriptions", ["created_at"], unique=False)

    op.create_table(
        "analyses",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("resume_id", sa.String(36), nullable=False),
        sa.Column("job_description_id", sa.String(36), nullable=False),
        sa.Column("overall_score", sa.Integer(), nullable=False),
        sa.Column("skills_score", sa.Integer(), nullable=False),
        sa.Column("experience_score", sa.Integer(), nullable=False),
        sa.Column("keyword_score", sa.Integer(), nullable=False),
        sa.Column("education_score", sa.Integer(), nullable=False),
        sa.Column("analysis_json", json_type(), nullable=False),
        *timestamp_columns("analyses"),
        sa.ForeignKeyConstraint(["resume_id"], ["resumes.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["job_description_id"], ["job_descriptions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_analyses_resume_id", "analyses", ["resume_id"], unique=False)
    op.create_index("ix_analyses_job_description_id", "analyses", ["job_description_id"], unique=False)
    op.create_index("ix_analyses_created_at", "analyses", ["created_at"], unique=False)

    op.create_table(
        "analysis_jobs",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("user_id", sa.String(36), nullable=False),
        sa.Column("resume_id", sa.String(36), nullable=False),
        sa.Column("job_description_id", sa.String(36), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="queued"),
        sa.Column("analysis_id", sa.String(36), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        *timestamp_columns("analysis_jobs"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["resume_id"], ["resumes.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["job_description_id"], ["job_descriptions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_analysis_jobs_user_id", "analysis_jobs", ["user_id"], unique=False)
    op.create_index("ix_analysis_jobs_status", "analysis_jobs", ["status"], unique=False)
    op.create_index("ix_analysis_jobs_created_at", "analysis_jobs", ["created_at"], unique=False)

    op.create_table(
        "interview_questions",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("analysis_id", sa.String(36), nullable=False),
        sa.Column("question", sa.Text(), nullable=False),
        sa.Column("category", sa.String(60), nullable=False),
        sa.Column("difficulty", sa.String(20), nullable=False),
        sa.Column("related_skill", sa.String(120), nullable=False),
        sa.Column("why_this_question", sa.Text(), nullable=False),
        sa.Column("expected_answer", sa.Text(), nullable=False),
        sa.Column("key_points", json_type(), nullable=False),
        sa.Column("common_mistakes", json_type(), nullable=False),
        *timestamp_columns("interview_questions"),
        sa.ForeignKeyConstraint(["analysis_id"], ["analyses.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_interview_questions_analysis_id", "interview_questions", ["analysis_id"], unique=False)
    op.create_index("ix_interview_questions_created_at", "interview_questions", ["created_at"], unique=False)

    op.create_table(
        "interview_evaluations",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("question_id", sa.String(36), nullable=False),
        sa.Column("answer", sa.Text(), nullable=False),
        sa.Column("evaluation_json", json_type(), nullable=False),
        *timestamp_columns("interview_evaluations"),
        sa.ForeignKeyConstraint(["question_id"], ["interview_questions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_interview_evaluations_question_id", "interview_evaluations", ["question_id"], unique=False)
    op.create_index("ix_interview_evaluations_created_at", "interview_evaluations", ["created_at"], unique=False)

    op.create_table(
        "learning_roadmaps",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("analysis_id", sa.String(36), nullable=False),
        sa.Column("skill", sa.String(120), nullable=False),
        sa.Column("priority", sa.String(20), nullable=False),
        sa.Column("estimated_time", sa.String(80), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("resources", json_type(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="Not started"),
        *timestamp_columns("learning_roadmaps"),
        sa.ForeignKeyConstraint(["analysis_id"], ["analyses.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_learning_roadmaps_analysis_id", "learning_roadmaps", ["analysis_id"], unique=False)
    op.create_index("ix_learning_roadmaps_created_at", "learning_roadmaps", ["created_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_learning_roadmaps_created_at", table_name="learning_roadmaps")
    op.drop_index("ix_learning_roadmaps_analysis_id", table_name="learning_roadmaps")
    op.drop_table("learning_roadmaps")
    op.drop_index("ix_interview_evaluations_created_at", table_name="interview_evaluations")
    op.drop_index("ix_interview_evaluations_question_id", table_name="interview_evaluations")
    op.drop_table("interview_evaluations")
    op.drop_index("ix_interview_questions_created_at", table_name="interview_questions")
    op.drop_index("ix_interview_questions_analysis_id", table_name="interview_questions")
    op.drop_table("interview_questions")
    op.drop_index("ix_analysis_jobs_created_at", table_name="analysis_jobs")
    op.drop_index("ix_analysis_jobs_status", table_name="analysis_jobs")
    op.drop_index("ix_analysis_jobs_user_id", table_name="analysis_jobs")
    op.drop_table("analysis_jobs")
    op.drop_index("ix_analyses_created_at", table_name="analyses")
    op.drop_index("ix_analyses_job_description_id", table_name="analyses")
    op.drop_index("ix_analyses_resume_id", table_name="analyses")
    op.drop_table("analyses")
    op.drop_index("ix_job_descriptions_created_at", table_name="job_descriptions")
    op.drop_index("ix_job_descriptions_user_id", table_name="job_descriptions")
    op.drop_table("job_descriptions")
    op.drop_index("ix_resume_chunks_created_at", table_name="resume_chunks")
    op.drop_index("ix_resume_chunks_resume_id", table_name="resume_chunks")
    op.drop_table("resume_chunks")
    op.drop_index("ix_resumes_created_at", table_name="resumes")
    op.drop_index("ix_resumes_user_id", table_name="resumes")
    op.drop_table("resumes")
    op.drop_index("ix_users_created_at", table_name="users")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
