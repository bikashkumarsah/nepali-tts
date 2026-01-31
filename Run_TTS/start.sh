#!/bin/bash
# Start TTS System
# This script starts both the transliteration service and TTS server

echo "Starting Nepali TTS System..."
echo ""

# Start transliteration service
echo "[1/2] Starting Transliteration Service..."
cd ../Transliterate_service
./run_service.sh
sleep 2

# Start TTS service
echo ""
echo "[2/2] Starting TTS Service..."
cd ../Run_TTS
echo "TTS Server will start on http://127.0.0.1:5003"
echo "Press Ctrl+C to stop"
echo ""
python app.py
