#!/bin/bash
# UI Test Runner — SoloCorp App
# Usage: ./tests/ui/run-tests.sh [visual|axe|lighthouse|all]

set -e
cd /data/projects/Lab-solocorp-os2.4

# Start server if not running
if ! curl -s http://127.0.0.1:8000/ > /dev/null 2>&1; then
  echo "Starting SoloCorp App on port 8000..."
  source .venv/bin/activate
  export PYTHONPATH=.
  # Fixture data root — copy ไป temp ก่อน start (แอปเขียน state กลับลง dir
  # ระหว่างรัน ถ้าชี้ตรง fixture จริงจะ drift) เหมือน playwright.config.ts
  rm -rf /tmp/opencode/ui-fixture-data
  cp -r tests/ui/fixtures/data /tmp/opencode/ui-fixture-data
  export SOLOCORP_DATA_DIR="/tmp/opencode/ui-fixture-data"
  export MAXPLUS_FREE_CREDITS_API_KEY=""
  export OPENCODE_SERVER_PASSWORD="${OPENCODE_SERVER_PASSWORD:-}"
  python -m solocorp_app --port 8000 &
  SERVER_PID=$!
  sleep 5
  trap "kill $SERVER_PID 2>/dev/null" EXIT
fi

MODE="${1:-all}"

case "$MODE" in
  visual)
    echo "=== Running Visual Regression Tests ==="
    tests/ui/node_modules/.bin/playwright test --config=tests/ui/playwright.config.ts
    ;;
  axe)
    echo "=== Running axe-core Accessibility Audit ==="
    node tests/ui/axe-audit.js
    ;;
  lighthouse)
    echo "=== Running Lighthouse CI ==="
    tests/ui/node_modules/.bin/lhci autorun
    ;;
  all)
    echo "=== Running All UI Tests ==="
    tests/ui/node_modules/.bin/playwright test --config=tests/ui/playwright.config.ts
    node tests/ui/axe-audit.js
    tests/ui/node_modules/.bin/lhci autorun
    ;;
  *)
    echo "Usage: $0 [visual|axe|lighthouse|all]"
    exit 1
    ;;
esac

echo "=== All tests completed ==="
