#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

UVICORN="$SCRIPT_DIR/venv/bin/uvicorn"
WORKERS=4

echo "Starting agents with $WORKERS workers each..."

$UVICORN agents.gateway_agent.app:app --host 0.0.0.0 --port 8000 --workers $WORKERS &
$UVICORN agents.retrieval_agent.app:app --host 0.0.0.0 --port 8001 --workers $WORKERS &
$UVICORN agents.reasoning_agent.app:app --host 0.0.0.0 --port 8002 --workers $WORKERS &
$UVICORN agents.security_agent.app:app --host 0.0.0.0 --port 8003 --workers $WORKERS &

echo "Waiting for servers to start..."
sleep 3
echo "All servers running:"
echo "  Gateway:     http://localhost:8000 ($WORKERS workers)"
echo "  Retrieval:   http://localhost:8001 ($WORKERS workers)"
echo "  Reasoning:   http://localhost:8002 ($WORKERS workers)"
echo "  Security:    http://localhost:8003 ($WORKERS workers)"
wait
