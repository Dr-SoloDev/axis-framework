#!/bin/bash
# SoloCorp OS — restart busd and verify real health (after reboot / deploy)
#
# Usage: scripts/restart-solocorp.sh [--yes]
#   --yes  confirm the non-systemd fallback that pkills a running busd
#
# Why (B5): busd has NO /health route — only /v1/health (central_bus/main.py).
# The old script curled /health and masked the failure with `|| echo ...done`,
# and it pkilled the daemon without asking. This version:
#   1. restarts via the real systemd user unit (solocorp-bus) when present
#   2. falls back to pkill ONLY with --yes
#   3. waits for /v1/health and returns the real exit code
#
# Test hooks (defaults are production values):
#   SOLOCORP_REPO_DIR, SOLOCORP_PYTHON, SOLOCORP_BUS_URL, SOLOCORP_BUS_UNIT,
#   SOLOCORP_HEALTH_TIMEOUT, SOLOCORP_GOVCTL_URL

set -u

REPO_DIR="${SOLOCORP_REPO_DIR:-/data/projects/Lab-solocorp-os2.4}"
PYTHON_BIN="${SOLOCORP_PYTHON:-$REPO_DIR/.venv/bin/python}"
BUS_URL="${SOLOCORP_BUS_URL:-http://127.0.0.1:8099/v1/health}"
BUS_UNIT="${SOLOCORP_BUS_UNIT:-solocorp-bus}"
HEALTH_TIMEOUT="${SOLOCORP_HEALTH_TIMEOUT:-30}"
GOVCTL_URL="${SOLOCORP_GOVCTL_URL:-http://127.0.0.1:8765/api/v1/health}"

ASSUME_YES=0
for arg in "$@"; do
  case "$arg" in
    --yes|-y) ASSUME_YES=1 ;;
    -h|--help) sed -n '2,12p' "$0"; exit 0 ;;
    *) echo "unknown argument: $arg (supported: --yes)" >&2; exit 2 ;;
  esac
done

cd "$REPO_DIR" || { echo "ERROR: repo not found: $REPO_DIR" >&2; exit 1; }
export PYTHONPATH="$REPO_DIR${PYTHONPATH:+:$PYTHONPATH}"

health_ok() { curl -sf -m 3 "$BUS_URL" >/dev/null 2>&1; }

wait_health() {
  local deadline=$(( SECONDS + $1 ))
  while (( SECONDS < deadline )); do
    health_ok && return 0
    sleep 1
  done
  health_ok
}

unit_exists() {
  command -v systemctl >/dev/null 2>&1 || return 1
  systemctl --user list-unit-files "${BUS_UNIT}.service" --no-legend 2>/dev/null \
    | grep -q "^${BUS_UNIT}\.service"
}

echo "--- busd before ---"
if health_ok; then
  echo "health: OK ($BUS_URL)"
else
  echo "health: DOWN ($BUS_URL)"
fi

if unit_exists; then
  echo "--- restart via systemd user unit ---"
  if ! systemctl --user restart "$BUS_UNIT"; then
    echo "ERROR: systemctl --user restart $BUS_UNIT failed" >&2
    exit 1
  fi
else
  echo "--- systemd unit $BUS_UNIT not found: fallback path ---"
  if pgrep -f "central_bus.main:app" >/dev/null 2>&1; then
    if [[ $ASSUME_YES -ne 1 ]]; then
      echo "ERROR: busd is running without the systemd unit; refusing to pkill it." >&2
      echo "       Re-run with --yes to confirm the kill, or start $BUS_UNIT instead." >&2
      exit 3
    fi
    echo "pkill busd (confirmed by --yes)"
    if ! pkill -f "central_bus.main:app"; then
      echo "ERROR: pkill failed" >&2
      exit 1
    fi
    sleep 2
  fi
  echo "starting busd via nohup"
  nohup "$PYTHON_BIN" -m uvicorn central_bus.main:app \
    --host 127.0.0.1 --port 8099 > /tmp/busd.log 2>&1 &
fi

echo "--- waiting for $BUS_URL (timeout ${HEALTH_TIMEOUT}s) ---"
if ! wait_health "$HEALTH_TIMEOUT"; then
  echo "ERROR: busd is NOT healthy after restart" >&2
  echo "  check: journalctl --user -u ${BUS_UNIT} -n 50  (systemd) or /tmp/busd.log (nohup)" >&2
  exit 1
fi
echo "✅ busd healthy: $BUS_URL"
curl -s -m 3 "$BUS_URL" | head -c 400
echo

echo "--- govctl (status only, not restarted) ---"
if curl -sf -m 3 "$GOVCTL_URL" >/dev/null 2>&1; then
  echo "govctl: OK ($GOVCTL_URL)"
else
  echo "govctl: DOWN or not listening on 8765 (start: scripts/start-services.sh)" >&2
fi

echo "--- docker (status only) ---"
if command -v docker >/dev/null 2>&1; then
  docker ps --format "table {{.Names}}\t{{.Status}}" | head -n 5
else
  echo "docker: not installed"
fi

exit 0
