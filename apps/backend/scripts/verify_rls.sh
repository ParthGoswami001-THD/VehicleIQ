#!/usr/bin/env bash
# verify_rls.sh — Verify row-level security is active on all tenant-scoped tables.
# Acceptance gate: each table must show "rls enabled=on".
#
# Usage:
#   DATABASE_URL=postgresql://vehicleiq:secret@localhost/vehicleiq \
#   ./scripts/verify_rls.sh

set -euo pipefail

DB_URL="${DATABASE_URL:-postgresql://vehicleiq:secret@localhost:5432/vehicleiq}"

TABLES=("vehicles" "anomalies" "maintenance_records")

echo "🔒 Verifying Row-Level Security on tenant-scoped tables..."
echo ""

ALL_PASS=true
for TABLE in "${TABLES[@]}"; do
  RLS=$(psql "${DB_URL}" -tAc "SELECT rowsecurity FROM pg_tables WHERE tablename = '${TABLE}'")
  if [[ "${RLS}" == "t" ]]; then
    echo "  ✓ ${TABLE} — RLS enabled"
  else
    echo "  ✗ ${TABLE} — RLS NOT enabled (run migration 002)"
    ALL_PASS=false
  fi
done

echo ""
echo "🔒 Verifying RLS policies exist..."
for TABLE in "${TABLES[@]}"; do
  POLICY_COUNT=$(psql "${DB_URL}" -tAc \
    "SELECT count(*) FROM pg_policies WHERE tablename = '${TABLE}'")
  if [[ "${POLICY_COUNT}" -gt 0 ]]; then
    echo "  ✓ ${TABLE} — ${POLICY_COUNT} polic(ies) defined"
  else
    echo "  ✗ ${TABLE} — no policies found"
    ALL_PASS=false
  fi
done

echo ""
if $ALL_PASS; then
  echo "✓ All RLS checks passed — tenant isolation is enforced at the database layer."
  exit 0
else
  echo "✗ RLS check failed — run: alembic upgrade head"
  exit 1
fi
