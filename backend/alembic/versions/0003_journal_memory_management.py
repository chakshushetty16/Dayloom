"""Complete journal collections, standalone memories, media links and prompts."""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0003_journal_memory_management"
down_revision = "0002_phase_2_auth_drive_media"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("memory_collections", sa.Column("cover_media_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "fk_memory_collections_cover_media_id_media_assets",
        "memory_collections",
        "media_assets",
        ["cover_media_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "ix_memory_collections_cover_media_id", "memory_collections", ["cover_media_id"]
    )
    op.create_index(
        "ix_memory_collections_user_dates",
        "memory_collections",
        ["user_id", "start_date", "end_date"],
    )
    op.create_check_constraint(
        "date_range_valid",
        "memory_collections",
        "end_date IS NULL OR start_date IS NULL OR end_date >= start_date",
    )

    op.add_column("memory_items", sa.Column("user_id", sa.Uuid(), nullable=True))
    op.add_column("memory_items", sa.Column("description", sa.Text(), nullable=True))
    op.add_column("memory_items", sa.Column("memory_date", sa.Date(), nullable=True))
    op.add_column(
        "memory_items", sa.Column("started_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column("memory_items", sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("memory_items", sa.Column("location_name", sa.String(length=255), nullable=True))
    op.execute(
        "UPDATE memory_items AS item SET user_id = collection.user_id, "
        "memory_date = COALESCE(collection.start_date, CAST(item.created_at AS DATE)), "
        "title = COALESCE(item.title, collection.title, 'Untitled memory') "
        "FROM memory_collections AS collection WHERE item.collection_id = collection.id"
    )
    op.alter_column("memory_items", "user_id", nullable=False)
    op.alter_column("memory_items", "memory_date", nullable=False)
    op.alter_column("memory_items", "title", nullable=False)
    op.create_foreign_key(
        "fk_memory_items_user_id_users",
        "memory_items",
        "users",
        ["user_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index("ix_memory_items_user_id", "memory_items", ["user_id"])
    op.drop_constraint(
        "fk_memory_items_collection_id_memory_collections", "memory_items", type_="foreignkey"
    )
    op.alter_column("memory_items", "collection_id", nullable=True)
    op.create_foreign_key(
        "fk_memory_items_collection_id_memory_collections",
        "memory_items",
        "memory_collections",
        ["collection_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_unique_constraint("uq_memory_items_id_user_id", "memory_items", ["id", "user_id"])
    op.create_index(
        "ix_memory_items_user_date", "memory_items", ["user_id", "memory_date", "created_at"]
    )
    op.create_check_constraint(
        "time_range_valid",
        "memory_items",
        "ended_at IS NULL OR started_at IS NULL OR ended_at >= started_at",
    )

    op.alter_column("memory_questions", "collection_id", nullable=True)
    op.add_column("memory_questions", sa.Column("memory_item_id", sa.Uuid(), nullable=True))
    op.add_column(
        "memory_questions",
        sa.Column(
            "options",
            sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql"),
            nullable=True,
        ),
    )
    op.add_column(
        "memory_questions",
        sa.Column("display_order", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "memory_questions",
        sa.Column("is_required", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.add_column(
        "memory_questions",
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.execute("UPDATE memory_questions SET question_type = 'text' WHERE question_type = 'open'")
    op.create_check_constraint(
        "question_type_values",
        "memory_questions",
        "question_type IN ('text', 'long_text', 'date', 'location', 'multiple_choice')",
    )
    op.create_check_constraint(
        "parent_required",
        "memory_questions",
        "memory_item_id IS NOT NULL OR collection_id IS NOT NULL",
    )
    op.create_foreign_key(
        "fk_memory_questions_memory_item_id_memory_items",
        "memory_questions",
        "memory_items",
        ["memory_item_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index("ix_memory_questions_memory_item_id", "memory_questions", ["memory_item_id"])
    op.create_index(
        "ix_memory_questions_item_order",
        "memory_questions",
        ["memory_item_id", "display_order"],
    )

    op.add_column(
        "memory_answers",
        sa.Column(
            "answer_data",
            sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql"),
            nullable=True,
        ),
    )

    # Existing media links are retained; the uniqueness prevents duplicate media on a memory.
    op.drop_constraint("uq_memory_item_media_memory_item_id", "memory_item_media", type_="unique")
    op.create_unique_constraint(
        "uq_memory_item_media_position", "memory_item_media", ["memory_item_id", "position"]
    )
    op.create_unique_constraint(
        "uq_memory_item_media_media", "memory_item_media", ["memory_item_id", "media_id"]
    )
    op.create_check_constraint("position_nonnegative", "memory_item_media", "position >= 0")


def downgrade() -> None:
    bind = op.get_bind()
    if bind.execute(
        sa.text("SELECT 1 FROM memory_items WHERE collection_id IS NULL LIMIT 1")
    ).first():
        raise RuntimeError(
            "Cannot downgrade while standalone memories exist; assign them to a collection first."
        )
    if bind.execute(
        sa.text("SELECT 1 FROM memory_questions WHERE collection_id IS NULL LIMIT 1")
    ).first():
        raise RuntimeError(
            "Cannot downgrade while memory-level questions exist; remove them first."
        )
    op.drop_constraint(
        op.f("ck_memory_item_media_position_nonnegative"), "memory_item_media", type_="check"
    )
    op.drop_constraint("uq_memory_item_media_media", "memory_item_media", type_="unique")
    op.drop_constraint("uq_memory_item_media_position", "memory_item_media", type_="unique")
    op.create_unique_constraint(
        "uq_memory_item_media_memory_item_id", "memory_item_media", ["memory_item_id", "position"]
    )
    op.drop_column("memory_answers", "answer_data")

    op.drop_index("ix_memory_questions_item_order", table_name="memory_questions")
    op.drop_index("ix_memory_questions_memory_item_id", table_name="memory_questions")
    op.drop_constraint(
        "fk_memory_questions_memory_item_id_memory_items", "memory_questions", type_="foreignkey"
    )
    op.drop_constraint(
        op.f("ck_memory_questions_parent_required"), "memory_questions", type_="check"
    )
    op.drop_constraint(
        op.f("ck_memory_questions_question_type_values"), "memory_questions", type_="check"
    )
    op.execute("UPDATE memory_questions SET question_type = 'open'")
    op.drop_column("memory_questions", "updated_at")
    op.drop_column("memory_questions", "is_required")
    op.drop_column("memory_questions", "display_order")
    op.drop_column("memory_questions", "options")
    op.drop_column("memory_questions", "memory_item_id")
    op.alter_column("memory_questions", "collection_id", nullable=False)

    op.drop_constraint(op.f("ck_memory_items_time_range_valid"), "memory_items", type_="check")
    op.drop_index("ix_memory_items_user_date", table_name="memory_items")
    op.drop_constraint("uq_memory_items_id_user_id", "memory_items", type_="unique")
    op.drop_index("ix_memory_items_user_id", table_name="memory_items")
    op.drop_constraint(
        "fk_memory_items_collection_id_memory_collections", "memory_items", type_="foreignkey"
    )
    op.create_foreign_key(
        "fk_memory_items_collection_id_memory_collections",
        "memory_items",
        "memory_collections",
        ["collection_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.alter_column("memory_items", "collection_id", nullable=False)
    op.drop_constraint("fk_memory_items_user_id_users", "memory_items", type_="foreignkey")
    op.drop_column("memory_items", "location_name")
    op.drop_column("memory_items", "ended_at")
    op.drop_column("memory_items", "started_at")
    op.drop_column("memory_items", "memory_date")
    op.drop_column("memory_items", "description")
    op.drop_column("memory_items", "user_id")

    op.drop_constraint(
        op.f("ck_memory_collections_date_range_valid"), "memory_collections", type_="check"
    )
    op.drop_index("ix_memory_collections_user_dates", table_name="memory_collections")
    op.drop_index("ix_memory_collections_cover_media_id", table_name="memory_collections")
    op.drop_constraint(
        "fk_memory_collections_cover_media_id_media_assets",
        "memory_collections",
        type_="foreignkey",
    )
    op.drop_column("memory_collections", "cover_media_id")
