# Nepali TTS System

A comprehensive Text-to-Speech system for the Nepali language, featuring automatic Roman transliteration and speech synthesis. This project integrates a transliteration service with a TTS model to convert Nepali Devanagari text into natural-sounding speech.

## Project Structure

The workspace is organized into the following main components:

- **`Transliterate_service/`**: A Flask-based service that converts Nepali Devanagari text into Roman script. This is often a necessary preprocessing step for certain TTS models.
- **`Run_TTS/`**: The main application for the Text-to-Speech generation. It includes a web interface (`app.py`, `templates/`) to interact with the system.
- **`TTSs/`**: Contains the core TTS library code (likely based on Coqui TTS) and related scripts for training and inference.
- **`TTS_Dataset/`**: Directory for datasets, including audio recordings (`wavs/`) and metadata (`metadata.csv`), used for training or fine-tuning models.

## Prerequisites

Before running the system, ensure you have the necessary dependencies installed. Using Conda or Python virtual environments is recommended to manage dependencies for different services.

### System Requirements

- Python 3.8+ (Specific versions may be required for different modules, see below)
- OS: macOS/Linux (scripts are shell scripts)

### Dependencies

- **Transliteration Service**: Requires `ai4bharat-transliteration`, `flask`.
- **TTS Service**: Requires `TTS` (Coqui TTS), `flask`, `requests`.

## Setup & Installation

1.  **Clone or Download** this repository.
2.  **Install Dependencies**: Check `requirements.txt` files in respective directories (`TTSs/`, `Transliterate_service/`, etc.) if available.

    ```bash
    # Example for TTSs
    pip install -r TTSs/requirements.txt
    ```

## Usage

The system operates using two main services that need to be running.

### 1. Transliteration Service

This service handles the text processing.

1.  Navigate to the directory:
    ```bash
    cd Transliterate_service
    ```
2.  Start the service:

    ```bash
    # Using the provided script
    ./run_service.sh

    # OR manually
    python3.8 app.py
    ```

    The service typically runs on **port 5000**.

### 2. TTS Service

This service generates the audio.

1.  Navigate to the directory (or the specific runner path found in `Guide.txt`):

    ```bash
    # According to Guide.txt
    cd TTSs/TTS/server
    python run1.py
    ```

    _Note: Check `Run_TTS/app.py` or `Guide.txt` for the exact entry point user application if `Run_TTS` is the intended front-end._

    If you are using the `Run_TTS` web application:

    ```bash
    cd Run_TTS
    python app.py
    ```

## Guide

For quick commands and specific paths, typically used by the developers, refer to:

- [Guide.txt](Guide.txt)

## Authors & Credits

- **TTS Library**: Based on [Coqui TTS](https://github.com/coqui-ai/TTS).
- **Transliteration**: Uses [AI4Bharat Transliteration](https://github.com/AI4Bharat/Indic-Transliteration-Library).
