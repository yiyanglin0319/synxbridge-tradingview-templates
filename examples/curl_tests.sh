#!/usr/bin/env bash
# Local tests for tools/local_webhook_receiver.py
# Start the receiver first:
#   python3 tools/local_webhook_receiver.py --out-dir ./signals
set -euo pipefail
BASE="http://127.0.0.1:8765"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

echo "Health check:"
curl -sS "$BASE/health"
echo

post() {
  local name="$1"
  echo "POST templates/${name}:"
  curl -sS -X POST "$BASE/signal" \
    -H "Content-Type: application/json" \
    --data @"$ROOT/templates/$name"
  echo
}

post buy.json
post sell.json
post close_buy.json
post close_sell.json
post close_all.json
post reverse_buy.json
post reverse_sell.json

echo "Done. JSON files are in ./signals/"
echo "Copy LocalWebhookSignal.json (or the latest file) into your MT5 MQL5/Files folder."
