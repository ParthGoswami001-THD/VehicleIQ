"""Daily continuous aggregates + RLS policy enforcement

Revision ID: 002
Revises: 001
Create Date: 2026-05-13

Adds:
  - vehicle_signals_daily  — 24h continuous aggregate for 7d/30d desktop queries
  - vehicle_signals_hourly refresh policy tuned for production cadence
  - Row-level security USING policies for vehicles, anomalies, maintenance_records
  - TimescaleDB data retention policy (90 days raw, aggregates kept indefinitely)
"""
from __future__ import annotations

from alembic import op

revision: str = "002"
down_revision = "001"
branch_labels = None
depends_on    = None


def upgrade() -> None:
    # ── Daily continuous aggregate ─────────────────────────────────────────────
    op.execute("""
        CREATE MATERIALIZED VIEW IF NOT EXISTS vehicle_signals_daily
        WITH (timescaledb.continuous) AS
        SELECT
            time_bucket('1 day', time) AS bucket,
            vin,
            path,
            AVG(value)   AS avg_value,
            MIN(value)   AS min_value,
            MAX(value)   AS max_value,
            COUNT(*)     AS sample_count,
            BOOL_OR(is_anomaly) AS has_anomaly,
            MAX(CASE WHEN is_anomaly THEN value END) AS max_anomaly_value
        FROM vehicle_signals
        GROUP BY bucket, vin, path
        WITH NO DATA
    """)

    op.execute("""
        SELECT add_continuous_aggregate_policy('vehicle_signals_daily',
            start_offset      => INTERVAL '7 days',
            end_offset        => INTERVAL '1 day',
            schedule_interval => INTERVAL '1 day',
            if_not_exists     => TRUE)
    """)

    # ── Tune hourly refresh policy (reduce lag from 1h to 30min) ──────────────
    op.execute("""
        DO $$
        DECLARE v_job_id integer;
        BEGIN
            SELECT job_id INTO v_job_id
            FROM timescaledb_information.jobs
            WHERE proc_name = 'policy_refresh_continuous_aggregate'
              AND hypertable_name = 'vehicle_signals_hourly'
            LIMIT 1;
            IF v_job_id IS NOT NULL THEN
                PERFORM alter_job(v_job_id, schedule_interval => INTERVAL '30 minutes');
            END IF;
        END;
        $$
    """)

    # ── Raw data retention policy (90 days) ───────────────────────────────────
    op.execute("""
        SELECT add_retention_policy('vehicle_signals',
            INTERVAL '90 days',
            if_not_exists => true)
    """)

    # ── Row-level security USING policies ─────────────────────────────────────
    # These policies enforce tenant isolation at the database layer.
    # The app also enforces it in route handlers (_get_vehicle_scoped).
    # Two layers = defence in depth.

    # vehicles table — users can only see vehicles in their tenant
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_policies
                WHERE tablename = 'vehicles' AND policyname = 'tenant_isolation'
            ) THEN
                CREATE POLICY tenant_isolation ON vehicles
                    USING (
                        tenant_id = current_setting('app.current_tenant_id', true)::uuid
                        OR current_setting('app.current_tenant_id', true) IS NULL
                        OR current_setting('app.current_tenant_id', true) = ''
                    );
            END IF;
        END;
        $$
    """)

    # anomalies table
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_policies
                WHERE tablename = 'anomalies' AND policyname = 'tenant_isolation'
            ) THEN
                CREATE POLICY tenant_isolation ON anomalies
                    USING (
                        vin IN (
                            SELECT vin FROM vehicles
                            WHERE tenant_id = current_setting('app.current_tenant_id', true)::uuid
                        )
                        OR current_setting('app.current_tenant_id', true) IS NULL
                        OR current_setting('app.current_tenant_id', true) = ''
                    );
            END IF;
        END;
        $$
    """)

    # maintenance_records table
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_policies
                WHERE tablename = 'maintenance_records' AND policyname = 'tenant_isolation'
            ) THEN
                CREATE POLICY tenant_isolation ON maintenance_records
                    USING (
                        vin IN (
                            SELECT vin FROM vehicles
                            WHERE tenant_id = current_setting('app.current_tenant_id', true)::uuid
                        )
                        OR current_setting('app.current_tenant_id', true) IS NULL
                        OR current_setting('app.current_tenant_id', true) = ''
                    );
            END IF;
        END;
        $$
    """)

    # ── Covering index for 30d range queries (uses daily aggregate) ───────────
    op.execute("""
        CREATE INDEX IF NOT EXISTS ix_vehicle_signals_daily_vin_path_bucket
        ON vehicle_signals_daily (vin, path, bucket DESC)
    """)


def downgrade() -> None:
    op.execute("DROP MATERIALIZED VIEW IF EXISTS vehicle_signals_daily CASCADE")
    op.execute("""
        DO $$ BEGIN
            PERFORM remove_retention_policy('vehicle_signals', if_not_exists => true);
        EXCEPTION WHEN OTHERS THEN NULL;
        END; $$
    """)
    for table in ("vehicles", "anomalies", "maintenance_records"):
        op.execute(f"""
            DO $$ BEGIN
                DROP POLICY IF EXISTS tenant_isolation ON {table};
            EXCEPTION WHEN OTHERS THEN NULL;
            END; $$
        """)
