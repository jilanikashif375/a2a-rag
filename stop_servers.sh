#!/usr/bin/env bash
lsof -ti:8000 -ti:8001 -ti:8002 -ti:8003 | xargs kill -9 2>/dev/null
echo "Servers stopped."
