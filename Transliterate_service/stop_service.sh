#!/bin/bash
# stop_service.sh

# Find the PID of the running app.py
# We look for any python process running app.py
PID=$(ps aux | grep "app.py" | grep -v grep | awk '{print $2}')

if [ -n "$PID" ]; then
    echo "Stopping Transliterate Service (PID: $PID)..."
    kill $PID
    echo "Service stopped."
else
    echo "Transliterate Service is not running."
fi
