#!/bin/bash
cd "$(dirname "$0")"
echo "Starting UNO MOTORS Workshop & Service Reminder System..."
if [ -x ".venv/bin/python3" ]; then
  exec .venv/bin/python3 server.py
else
  exec python3 server.py
fi
