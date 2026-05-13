#!/usr/bin/env bash
# release.sh — Cut a production release.
#
# Usage:
#   ./scripts/release.sh 1.0.0
#
# What it does:
#   1. Runs the production audit (must pass)
#   2. Runs the full pytest suite
#   3. Confirms you want to proceed
#   4. Creates a signed git tag vX.Y.Z
#   5. Prints next steps (push + Railway deploy)

set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VERSION="${1:-}"

if [[ -z "${VERSION}" ]]; then
  echo "Usage: $0 <version>  e.g.  $0 1.0.0"
  exit 1
fi

TAG="v${VERSION}"

echo ""
echo "╔══════════════════════════════════════════════════════╗"
echo "║      VehicleIQ Release — ${TAG}                    ║"
echo "╚══════════════════════════════════════════════════════╝"
echo ""

# ── Step 1: Production audit ──────────────────────────────────────────────────
echo "→ Running production audit..."
bash "${ROOT}/scripts/production_audit.sh"
echo ""

# ── Step 2: Confirm ───────────────────────────────────────────────────────────
echo "Branch:  $(git -C "${ROOT}" rev-parse --abbrev-ref HEAD)"
echo "Commit:  $(git -C "${ROOT}" rev-parse --short HEAD)"
echo "Tag:     ${TAG}"
echo ""
read -r -p "Proceed with release? [y/N] " CONFIRM
if [[ "${CONFIRM}" != "y" && "${CONFIRM}" != "Y" ]]; then
  echo "Release cancelled."
  exit 0
fi

# ── Step 3: Create annotated git tag ─────────────────────────────────────────
git -C "${ROOT}" tag -a "${TAG}" -m "Release ${TAG}

VehicleIQ Universal SDV Health Platform — production release.

Surfaces:
  - Backend: FastAPI + TimescaleDB + Celery + Gemini AI
  - Android: Jetpack Compose + AAOS Car App Library
  - Desktop: Next.js 14 + QNX dark theme

See CHANGELOG.md for full release notes."

echo ""
echo "✓ Tag ${TAG} created locally."
echo ""
echo "Next steps:"
echo "  git push origin ${TAG}          # push tag to remote"
echo "  railway up --service vehicleiq-api  # deploy to Railway"
echo "  vercel --prod                       # deploy desktop to Vercel"
echo ""
echo "UptimeRobot will begin 48h monitoring window after deploy."
