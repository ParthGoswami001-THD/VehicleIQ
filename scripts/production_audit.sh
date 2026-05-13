#!/usr/bin/env bash
# production_audit.sh — Sprint 15-16 code review gate.
#
# Checks for patterns that must not appear in production code:
#   - print() statements in Python (use structlog)
#   - console.log in TypeScript (except dev stubs)
#   - TODO / FIXME comments in source
#   - Hardcoded secrets / API key patterns
#   - Missing .env.example files
#
# Usage: ./scripts/production_audit.sh
# Exit code: 0 = all clean, 1 = issues found

set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ISSUES=0

red()   { printf '\033[0;31m%s\033[0m\n' "$*"; }
green() { printf '\033[0;32m%s\033[0m\n' "$*"; }
warn()  { printf '\033[0;33m%s\033[0m\n' "$*"; }

echo ""
echo "╔══════════════════════════════════════════════════════╗"
echo "║         VehicleIQ Production Audit v1.0.0           ║"
echo "╚══════════════════════════════════════════════════════╝"
echo ""

# ── 1. Python print() statements ─────────────────────────────────────────────
echo "── [1/6] Checking for print() in Python source files..."
PRINT_HITS=$(grep -rn "^\s*print(" \
  "${ROOT}/apps/backend/app" \
  --include="*.py" \
  --exclude-dir=__pycache__ 2>/dev/null || true)

if [[ -n "${PRINT_HITS}" ]]; then
  red "  ✗ Found print() statements (use structlog instead):"
  echo "${PRINT_HITS}" | head -10
  ISSUES=$((ISSUES + 1))
else
  green "  ✓ No print() statements in Python source"
fi

# ── 2. console.log in TypeScript ──────────────────────────────────────────────
echo "── [2/6] Checking for console.log in TypeScript source..."
LOG_HITS=$(grep -rn "console\.log(" \
  "${ROOT}/apps/desktop/src" \
  --include="*.ts" --include="*.tsx" 2>/dev/null || true)

if [[ -n "${LOG_HITS}" ]]; then
  warn "  ⚠ Found console.log (acceptable only in dev hooks):"
  echo "${LOG_HITS}" | head -5
else
  green "  ✓ No console.log in TypeScript source"
fi

# ── 3. TODO / FIXME in source ─────────────────────────────────────────────────
echo "── [3/6] Checking for TODO / FIXME in source files..."
TODO_HITS=$(grep -rn "\(TODO\|FIXME\|HACK\|XXX\)" \
  "${ROOT}/apps/backend/app" \
  "${ROOT}/apps/desktop/src" \
  --include="*.py" --include="*.ts" --include="*.tsx" \
  --exclude-dir=__pycache__ 2>/dev/null || true)

if [[ -n "${TODO_HITS}" ]]; then
  warn "  ⚠ Found TODO/FIXME comments (resolve or document as known):"
  echo "${TODO_HITS}" | head -10
else
  green "  ✓ No TODO/FIXME comments in source"
fi

# ── 4. Hardcoded secrets ──────────────────────────────────────────────────────
echo "── [4/6] Checking for hardcoded secrets..."
SECRET_PATTERNS='(AIza[0-9A-Za-z_-]{35}|sk-ant-[a-zA-Z0-9]+|AAAA[A-Za-z0-9_-]{7}|-----BEGIN [A-Z]+ PRIVATE KEY)'
SECRET_HITS=$(grep -rn -E "${SECRET_PATTERNS}" \
  "${ROOT}/apps/backend/app" \
  "${ROOT}/apps/desktop/src" \
  "${ROOT}/apps/android" \
  --include="*.py" --include="*.ts" --include="*.tsx" --include="*.kt" \
  --exclude-dir=__pycache__ 2>/dev/null || true)

if [[ -n "${SECRET_HITS}" ]]; then
  red "  ✗ Potential hardcoded secrets found:"
  echo "${SECRET_HITS}"
  ISSUES=$((ISSUES + 1))
else
  green "  ✓ No hardcoded secrets detected"
fi

# ── 5. .env.example files present ────────────────────────────────────────────
echo "── [5/6] Checking .env.example files are committed..."
REQUIRED_ENVS=(
  "apps/backend/.env.example"
  "apps/desktop/.env.local.example"
)
for ENV_FILE in "${REQUIRED_ENVS[@]}"; do
  if [[ -f "${ROOT}/${ENV_FILE}" ]]; then
    green "  ✓ ${ENV_FILE}"
  else
    red "  ✗ Missing: ${ENV_FILE}"
    ISSUES=$((ISSUES + 1))
  fi
done

# ── 6. No Python source references to hardcoded localhost ────────────────────
echo "── [6/6] Checking for hardcoded localhost URLs in source..."
LOCALHOST_HITS=$(grep -rn '"http://localhost' \
  "${ROOT}/apps/backend/app" \
  --include="*.py" \
  --exclude-dir=__pycache__ 2>/dev/null || true)

if [[ -n "${LOCALHOST_HITS}" ]]; then
  warn "  ⚠ Hardcoded localhost URLs (should come from settings):"
  echo "${LOCALHOST_HITS}" | head -5
else
  green "  ✓ No hardcoded localhost URLs in Python source"
fi

# ── Summary ───────────────────────────────────────────────────────────────────
echo ""
echo "────────────────────────────────────────────────────────"
if [[ "${ISSUES}" -eq 0 ]]; then
  green "  ✓ AUDIT PASSED — ${ISSUES} blocking issues found"
  echo "    Ready for v1.0.0 release tag."
else
  red   "  ✗ AUDIT FAILED — ${ISSUES} blocking issue(s) found"
  echo  "    Resolve all red items before tagging v1.0.0."
  exit 1
fi
echo ""
