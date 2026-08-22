#!/usr/bin/env bash
cd "$(dirname "$0")"
echo "Starting FitForge AI in FREE local mode..."
python3 run_free_server.py || python run_free_server.py
