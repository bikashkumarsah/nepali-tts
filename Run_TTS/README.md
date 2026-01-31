# Nepali TTS System

A complete Text-to-Speech system for Nepali language with automatic Roman transliteration.

## System Architecture

This TTS system consists of two services:

1. **Transliteration Service** (Port 5000): Converts Nepali Devanagari text to Roman script
2. **TTS Service** (Port 5003): Synthesizes speech from text

## Prerequisites

- **Python Environments**:
  - `translit_env`: Conda environment for transliteration service
  - Base Anaconda (Python 3.11): For TTS service
  
- **Required Packages**:
  - `ai4bharat-transliteration` (in translit_env)
  - `TTS` (Coqui TTS)
  - `flask`, `requests`

## Directory Structure

```
TTS_2/
├── Transliterate_service/     # Transliteration API
│   ├── app.py                 # Flask server
│   ├── run_service.sh         # Start script
│   └── stop_service.sh        # Stop script
│
└── Run_TTS/                   # TTS Application
    ├── app.py                 # TTS Flask server
    ├── static/                # Images and assets
    │   └── tts_photo.png
    └── templates/             # Web UI
        └── index.html
```

## Quick Start

### 1. Start Transliteration Service

```bash
cd Transliterate_service
./run_service.sh
```

This will start the service in the background. Check logs at `service.log`.

### 2. Start TTS Service

```bash
cd Run_TTS
python app.py
```

### 3. Access the Application

Open your browser: **http://127.0.0.1:5003**

## Configuration

### TTS Model Paths

Edit `app.py` lines 25-26 to update model paths:

```python
self.config_path = "/path/to/your/config.json"
self.model_path = "/path/to/your/checkpoint.pth"
```

### Transliteration Service URL

Edit `app.py` line 112 if the transliteration service is on a different port:

```python
transliteration_url = "http://127.0.0.1:5000/transliterate"
```

## Usage

1. **Type or paste** Nepali or English text in the text area
2. **Click** "Synthesize Audio"
3. **Listen** to the generated speech

The system automatically:
- Detects if input is Nepali (Devanagari) or English
- Converts Nepali to Roman script for pronunciation
- Synthesizes natural-sounding speech

## Stopping Services

### Stop Transliteration Service
```bash
cd Transliterate_service
./stop_service.sh
```

### Stop TTS Service
Press `Ctrl+C` in the terminal running the TTS service.

## Troubleshooting

### Transliteration Service Not Working
- Check if it's running: `ps aux | grep "app.py"`
- View logs: `cat Transliterate_service/service.log`
- Restart: `./stop_service.sh && ./run_service.sh`

### TTS Model Not Found
- Verify model paths in `app.py` (lines 25-26)
- Ensure checkpoint and config files exist

### Port Already in Use
- Change port in `app.py` (line 30 for TTS, or Transliterate_service/app.py line 87 for transliteration)

## Technical Details

- **TTS Engine**: Coqui VITS
- **Transliteration**: AI4Bharat XlitEngine
- **Sample Rate**: 22050 Hz
- **Framework**: Flask
