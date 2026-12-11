"""Phase 2 Google auth, Drive connection, and media upload foundation."""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0002_phase_2_auth_drive_media"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "auth_sessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("refresh_token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_auth_sessions")),
        sa.UniqueConstraint("refresh_token_hash", name="uq_auth_sessions_refresh_token_hash"),
    )
    op.create_index(op.f("ix_auth_sessions_user_id"), "auth_sessions", ["user_id"])
    op.create_index(
        "ix_auth_sessions_user_active", "auth_sessions", ["user_id", "revoked_at", "expires_at"]
    )

    op.create_table(
        "oauth_states",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("state_hash", sa.String(length=64), nullable=False),
        sa.Column("flow", sa.String(length=20), nullable=False),
        sa.Column("nonce", sa.String(length=128), nullable=False),
        sa.Column("encrypted_code_verifier", sa.LargeBinary(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column("auth_session_id", sa.Uuid(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "flow IN ('sign_in', 'drive')", name=op.f("ck_oauth_states_oauth_state_flow_values")
        ),
        sa.ForeignKeyConstraint(["auth_session_id"], ["auth_sessions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_oauth_states")),
        sa.UniqueConstraint("state_hash", name="uq_oauth_states_state_hash"),
    )
    op.create_index(op.f("ix_oauth_states_auth_session_id"), "oauth_states", ["auth_session_id"])
    op.create_index(op.f("ix_oauth_states_expires_at"), "oauth_states", ["expires_at"])
    op.create_index(op.f("ix_oauth_states_user_id"), "oauth_states", ["user_id"])

    op.add_column(
        "drive_connections",
        sa.Column(
            "folders",
            sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql"),
            nullable=False,
            server_default=sa.text("'{}'"),
        ),
    )
    op.create_unique_constraint("uq_drive_connections_user_id", "drive_connections", ["user_id"])

    op.add_column("media_assets", sa.Column("category", sa.String(length=16), nullable=True))
    op.add_column(
        "media_assets", sa.Column("idempotency_key", sa.String(length=128), nullable=True)
    )
    op.add_column("media_assets", sa.Column("content_sha256", sa.String(length=64), nullable=True))
    op.execute(
        "UPDATE media_assets SET category = CASE "
        "WHEN mime_type LIKE 'image/%' THEN 'photo' "
        "WHEN mime_type LIKE 'video/%' THEN 'video' ELSE 'audio' END "
        "WHERE category IS NULL"
    )
    op.alter_column("media_assets", "category", nullable=False)
    op.create_check_constraint(
        op.f("ck_media_assets_media_category_values"),
        "media_assets",
        "category IN ('photo', 'video', 'audio')",
    )
    op.create_index(
        "ix_media_assets_user_idempotency_key",
        "media_assets",
        ["user_id", "idempotency_key"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_media_assets_user_idempotency_key", table_name="media_assets")
    op.drop_constraint(op.f("ck_media_assets_media_category_values"), "media_assets", type_="check")
    op.drop_column("media_assets", "content_sha256")
    op.drop_column("media_assets", "idempotency_key")
    op.drop_column("media_assets", "category")
    op.drop_constraint("uq_drive_connections_user_id", "drive_connections", type_="unique")
    op.drop_column("drive_connections", "folders")
    op.drop_index(op.f("ix_oauth_states_user_id"), table_name="oauth_states")
    op.drop_index(op.f("ix_oauth_states_expires_at"), table_name="oauth_states")
    op.drop_index(op.f("ix_oauth_states_auth_session_id"), table_name="oauth_states")
    op.drop_table("oauth_states")
    op.drop_index("ix_auth_sessions_user_active", table_name="auth_sessions")
    op.drop_index(op.f("ix_auth_sessions_user_id"), table_name="auth_sessions")
    op.drop_table("auth_sessions")
