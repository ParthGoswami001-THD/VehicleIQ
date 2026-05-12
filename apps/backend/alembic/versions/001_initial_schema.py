"""Initial schema with TimescaleDB hypertable

Revision ID: 001
Revises:
Create Date: 2026-05-13
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Enable TimescaleDB extension
    op.execute("CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE")

    # ── tenants ───────────────────────────────────────────────────────────────
    op.create_table(
        "tenants",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("plan", sa.String(50), server_default="free", nullable=False),
        sa.Column("is_active", sa.Boolean, server_default="true", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # ── users ─────────────────────────────────────────────────────────────────
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("firebase_uid", sa.String(128), nullable=False, unique=True),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("display_name", sa.String(255), nullable=True),
        sa.Column("role", sa.String(50), server_default="viewer", nullable=False),
        sa.Column("is_active", sa.Boolean, server_default="true", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_users_firebase_uid", "users", ["firebase_uid"])
    op.create_index("ix_users_tenant_id", "users", ["tenant_id"])

    # ── vehicles ──────────────────────────────────────────────────────────────
    op.create_table(
        "vehicles",
        sa.Column("vin", sa.String(17), primary_key=True, nullable=False),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("oem", sa.String(100), nullable=True),
        sa.Column("model", sa.String(100), nullable=True),
        sa.Column("year", sa.Integer, nullable=True),
        sa.Column("health_score", sa.Float, server_default="100.0", nullable=False),
        sa.Column("last_seen", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_demo", sa.Boolean, server_default="false", nullable=False),
        sa.Column("twin_state", postgresql.JSONB, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_vehicles_tenant_id", "vehicles", ["tenant_id"])

    # ── vehicle_signals (TimescaleDB hypertable) ──────────────────────────────
    op.create_table(
        "vehicle_signals",
        sa.Column("time", sa.DateTime(timezone=True), primary_key=True, nullable=False),
        sa.Column("vin", sa.String(17), primary_key=True, nullable=False),
        sa.Column("path", sa.String(255), primary_key=True, nullable=False),
        sa.Column("value", sa.Float, nullable=False),
        sa.Column("unit", sa.String(50), nullable=True),
        sa.Column("is_anomaly", sa.Boolean, server_default="false", nullable=False),
        sa.Column("severity", sa.String(20), server_default="normal", nullable=False),
        sa.Column("confidence", sa.Float, server_default="1.0", nullable=False),
        sa.ForeignKeyConstraint(["vin"], ["vehicles.vin"], ondelete="CASCADE"),
    )
    op.create_index(
        "ix_vehicle_signals_vin_path_time",
        "vehicle_signals",
        ["vin", "path", "time"],
    )

    # Convert to TimescaleDB hypertable — partition by week
    op.execute(
        "SELECT create_hypertable('vehicle_signals', 'time', "
        "chunk_time_interval => INTERVAL '7 days', if_not_exists => TRUE)"
    )

    # Continuous aggregates for desktop dashboard history queries
    op.execute("""
        CREATE MATERIALIZED VIEW vehicle_signals_hourly
        WITH (timescaledb.continuous) AS
        SELECT
            time_bucket('1 hour', time) AS bucket,
            vin,
            path,
            AVG(value) AS avg_value,
            MIN(value) AS min_value,
            MAX(value) AS max_value,
            COUNT(*) AS sample_count,
            BOOL_OR(is_anomaly) AS has_anomaly
        FROM vehicle_signals
        GROUP BY bucket, vin, path
        WITH NO DATA
    """)

    op.execute("""
        SELECT add_continuous_aggregate_policy('vehicle_signals_hourly',
            start_offset => INTERVAL '3 hours',
            end_offset => INTERVAL '1 hour',
            schedule_interval => INTERVAL '1 hour')
    """)

    # ── anomalies ─────────────────────────────────────────────────────────────
    op.create_table(
        "anomalies",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("vin", sa.String(17), nullable=False),
        sa.Column("path", sa.String(255), nullable=False),
        sa.Column("severity", sa.String(20), nullable=False),
        sa.Column("fault_type", sa.String(100), nullable=False),
        sa.Column("value", sa.Float, nullable=True),
        sa.Column("threshold", sa.Float, nullable=True),
        sa.Column("confidence", sa.Float, server_default="1.0", nullable=False),
        sa.Column("claude_explanation", sa.Text, nullable=True),
        sa.Column("claude_repair_json", sa.Text, nullable=True),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("acknowledged_by", sa.String(128), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["vin"], ["vehicles.vin"], ondelete="CASCADE"),
    )
    op.create_index("ix_anomalies_vin", "anomalies", ["vin"])
    op.create_index("ix_anomalies_severity", "anomalies", ["severity"])

    # ── maintenance_records ───────────────────────────────────────────────────
    op.create_table(
        "maintenance_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("vin", sa.String(17), nullable=False),
        sa.Column("component", sa.String(100), nullable=False),
        sa.Column("rul_days", sa.Integer, nullable=True),
        sa.Column("urgency", sa.String(20), server_default="low", nullable=False),
        sa.Column("basis", sa.Text, nullable=True),
        sa.Column("health_score", sa.Float, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["vin"], ["vehicles.vin"], ondelete="CASCADE"),
    )
    op.create_index("ix_maintenance_vin", "maintenance_records", ["vin"])

    # ── notifications ─────────────────────────────────────────────────────────
    op.create_table(
        "notifications",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("type", sa.String(50), nullable=False),
        sa.Column("payload", postgresql.JSONB, nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_notifications_user_id", "notifications", ["user_id"])

    # ── Row-level security ────────────────────────────────────────────────────
    for table in ("vehicles", "anomalies", "maintenance_records"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")

    # Demo tenant seed
    op.execute("""
        INSERT INTO tenants (id, name, plan)
        VALUES ('00000000-0000-0000-0000-000000000001', 'VehicleIQ Demo', 'demo')
        ON CONFLICT DO NOTHING
    """)


def downgrade() -> None:
    op.execute("DROP MATERIALIZED VIEW IF EXISTS vehicle_signals_hourly CASCADE")
    op.drop_table("notifications")
    op.drop_table("maintenance_records")
    op.drop_table("anomalies")
    op.drop_table("vehicle_signals")
    op.drop_table("vehicles")
    op.drop_table("users")
    op.drop_table("tenants")
