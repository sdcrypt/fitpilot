#!/usr/bin/env bash
# daily_run.sh — chains all three agents in sequence.
# Add to cron on Ubuntu laptop (runs at 06:00 every day):
#   crontab -e
#   0 6 * * * /path/to/fitpilot/tools/social/daily_run.sh >> /var/log/fitpilot.log 2>&1

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DB="${SCRIPT_DIR}/trending_signals.db"
BRIEFS="${SCRIPT_DIR}/content_briefs.json"
VENV="${SCRIPT_DIR}/.venv"

echo ""
echo "═══════════════════════════════════════════════"
echo "  FitPilot Daily Run — $(date '+%Y-%m-%d %H:%M')"
echo "═══════════════════════════════════════════════"

if [[ -f "${SCRIPT_DIR}/.env" ]]; then
    set -a; source "${SCRIPT_DIR}/.env"; set +a
fi

if [[ -d "${VENV}" ]]; then
    source "${VENV}/bin/activate"
fi

echo ""
echo "[1/3] Trend Scout..."
python "${SCRIPT_DIR}/trend_scout.py" --db "${DB}" || echo "[warn] Trend scout had errors"

echo ""
echo "[2/4] Viral Finder — surfacing real trending content with links..."
python "${SCRIPT_DIR}/viral_finder.py" \
    --db "${DB}" \
    --top 5 \
    --output "${SCRIPT_DIR}/viral_report.md" || echo "[warn] Viral finder had errors"

echo ""
echo "[3/4] Content Brief Generator..."
python "${SCRIPT_DIR}/content_brief.py" --db "${DB}" --top 5 --output "${BRIEFS}" || echo "[warn] Brief generator had errors"

echo ""
echo "[4/4] Analytics Tracker..."
python "${SCRIPT_DIR}/analytics_tracker.py" --db "${DB}" || echo "[warn] Analytics tracker had errors"

echo ""
echo "═══════════════════════════════════════════════"
echo "  Done. Briefs → ${BRIEFS}"
echo "═══════════════════════════════════════════════"
