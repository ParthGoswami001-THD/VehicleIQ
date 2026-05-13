#!/usr/bin/env bash
# warm_cache.sh — Pre-warm Claude/Gemini report cache for all demo vehicles.
# Run this 60 seconds before a demo session starts.
#
# Usage:
#   ./scripts/warm_cache.sh https://vehicleiq-api.railway.app <firebase-jwt>

set -euo pipefail

BASE_URL="${1:-http://localhost:8000}"
JWT="${2:-demo-token}"

VINS=(
  "VIN-BMW-001" "VIN-VW-002" "VIN-TY-003" "VIN-FD-004"
  "VIN-HY-005"  "VIN-MB-006" "VIN-RV-007" "VIN-GM-008"
)

echo "🔥 Pre-warming report cache for ${#VINS[@]} demo vehicles..."
echo "   Target: ${BASE_URL}"
echo ""

for VIN in "${VINS[@]}"; do
  RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" \
    -H "Authorization: Bearer ${JWT}" \
    "${BASE_URL}/api/v1/reports/${VIN}")

  if [[ "${RESPONSE}" == "200" ]]; then
    echo "  ✓ ${VIN} — cached"
  else
    echo "  ✗ ${VIN} — HTTP ${RESPONSE}"
  fi
  sleep 0.5   # avoid hitting rate limit
done

echo ""
echo "✓ Cache warming complete. Demo vehicles are ready."
