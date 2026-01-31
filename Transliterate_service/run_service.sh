#!/bin/bash
# run_service.sh

# Change to the directory of the script
cd "$(dirname "$0")"

# Try to find conda and activate the environment
# This covers common installation paths for Anaconda/Miniconda on macOS
if [ -f "$HOME/anaconda3/etc/profile.d/conda.sh" ]; then
    source "$HOME/anaconda3/etc/profile.d/conda.sh"
elif [ -f "$HOME/opt/anaconda3/etc/profile.d/conda.sh" ]; then
    source "$HOME/opt/anaconda3/etc/profile.d/conda.sh"
elif [ -f "$HOME/miniconda3/etc/profile.d/conda.sh" ]; then
    source "$HOME/miniconda3/etc/profile.d/conda.sh"
fi

# Activate the environment
# We use 'conda activate' if we sourced the script, otherwise we assume the user might have it in path
conda activate translit_env 2>/dev/null || echo "Could not explicitly activate 'translit_env', assuming current environment is correct."

echo "Using Python: $(which python)"

# Check if app.py is already running
# We check for a python process running app.py
PID=$(ps aux | grep "app.py" | grep -v grep | awk '{print $2}')

if [ -n "$PID" ]; then
    echo "Transliterate Service is already running with PID: $PID"
else
    echo "Starting Transliterate Service using nohup..."
    nohup python app.py > service.log 2>&1 &
    # Get the PID of the last background process
    NEW_PID=$!
    echo "Service started with PID: $NEW_PID"
    echo "Logs are being written to $(pwd)/service.log"
fi
