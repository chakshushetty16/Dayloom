"""Phase 4 story generation fields, revision metadata, and generation job tracking."""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0004_phase_4_story_generation"
down_revision = "0003_journal_memory_management"
branch_labels = None
depends_on = None

JSON_VALUE = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.add_column("stories", sa.Column("memory_item_id", sa.Uuid(), nullable=True))
    op.add_column(
        "stories",
        sa.Column(
            "story_type",
            sa.String(length=40),
            nullable=False,
            server_default="personal_memory",
        ),
    )
    op.add_column("stories", sa.Column("plain_text", sa.Text(), nullable=True))
    op.add_column(
        "stories",
        sa.Column("tone", sa.String(length=40), nullable=False, server_default="natural"),
    )
    op.add_column(
        "stories",
        sa.Column(
            "narration_style",
            sa.String(length=20),
            nullable=False,
            server_default="first_person",
        ),
    )
    op.add_column(
        "stories",
        sa.Column("length", sa.String(length=20), nullable=False, server_default="medium"),
    )
    op.add_column(
        "stories",
        sa.Column("language", sa.String(length=32), nullable=False, server_default="en"),
    )
    op.add_column("stories", sa.Column("provider", sa.String(length=40), nullable=True))
    op.add_column("stories", sa.Column("model", sa.String(length=120), nullable=True))
    op.add_column(
        "stories",
        sa.Column(
            "generation_metadata",
            JSON_VALUE,
            nullable=False,
            server_default=sa.text("'{}'"),
        ),
    )
    op.create_foreign_key(
        "fk_stories_memory_item_id_memory_items",
        "stories",
        "memory_items",
        ["memory_item_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_stories_memory_item_id", "stories", ["memory_item_id"])
    op.create_index("ix_stories_user_created", "stories", ["user_id", "created_at"])
    op.create_check_constraint(
        "story_type_values",
        "stories",
        "story_type IN ('personal_memory', 'short_memory', 'detailed_journal', "
        "'trip_story', 'recap')",
    )
    op.create_check_constraint(
        "story_tone_values",
        "stories",
        "tone IN ('natural', 'warm', 'nostalgic', 'conversational', 'reflective', "
        "'simple', 'descriptive')",
    )
    op.create_check_constraint(
        "story_narration_style_values",
        "stories",
        "narration_style IN ('first_person', 'third_person')",
    )
    op.create_check_constraint(
        "story_length_values",
        "stories",
        "length IN ('short', 'medium', 'long')",
    )

    op.add_column("story_revisions", sa.Column("plain_text", sa.Text(), nullable=True))
    op.add_column(
        "story_revisions",
        sa.Column(
            "change_type",
            sa.String(length=40),
            nullable=False,
            server_default="generated",
        ),
    )
    op.add_column("story_revisions", sa.Column("provider", sa.String(length=40), nullable=True))
    op.add_column("story_revisions", sa.Column("model", sa.String(length=120), nullable=True))
    op.create_unique_constraint(
        "uq_story_revisions_story_version", "story_revisions", ["story_id", "version"]
    )
    op.create_check_constraint(
        "story_revision_change_type_values",
        "story_revisions",
        "change_type IN ('generated', 'manual_edit', 'regenerated', "
        "'section_improved', 'restored')",
    )

    op.add_column("generation_jobs", sa.Column("provider", sa.String(length=40), nullable=True))
    op.add_column("generation_jobs", sa.Column("model", sa.String(length=120), nullable=True))
    op.add_column(
        "generation_jobs", sa.Column("idempotency_key", sa.String(length=128), nullable=True)
    )
    op.add_column(
        "generation_jobs",
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "generation_jobs",
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(
        "ix_generation_jobs_user_idempotency_key",
        "generation_jobs",
        ["user_id", "idempotency_key"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_generation_jobs_user_idempotency_key", table_name="generation_jobs")
    op.drop_column("generation_jobs", "completed_at")
    op.drop_column("generation_jobs", "started_at")
    op.drop_column("generation_jobs", "idempotency_key")
    op.drop_column("generation_jobs", "model")
    op.drop_column("generation_jobs", "provider")

    op.drop_constraint(
        "story_revision_change_type_values", "story_revisions", type_="check"
    )
    op.drop_constraint("uq_story_revisions_story_version", "story_revisions", type_="unique")
    op.drop_column("story_revisions", "model")
    op.drop_column("story_revisions", "provider")
    op.drop_column("story_revisions", "change_type")
    op.drop_column("story_revisions", "plain_text")

    op.drop_constraint("story_length_values", "stories", type_="check")
    op.drop_constraint("story_narration_style_values", "stories", type_="check")
    op.drop_constraint("story_tone_values", "stories", type_="check")
    op.drop_constraint("story_type_values", "stories", type_="check")
    op.drop_index("ix_stories_user_created", table_name="stories")
    op.drop_index("ix_stories_memory_item_id", table_name="stories")
    op.drop_constraint("fk_stories_memory_item_id_memory_items", "stories", type_="foreignkey")
    op.drop_column("stories", "generation_metadata")
    op.drop_column("stories", "model")
    op.drop_column("stories", "provider")
    op.drop_column("stories", "language")
    op.drop_column("stories", "length")
    op.drop_column("stories", "narration_style")
    op.drop_column("stories", "tone")
    op.drop_column("stories", "plain_text")
    op.drop_column("stories", "story_type")
    op.drop_column("stories", "memory_item_id")
