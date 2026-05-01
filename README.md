## Project Overview:

Building natural-sounding speech synthesis for low-resource languages is notoriously difficult. Most existing Nepali TTS systems rely on outdated concatenative methods that sound robotic and unnatural. To solve this, I co-developed a complete, end-to-end deep learning Text-to-Speech (TTS) pipeline that converts Nepali text into high-fidelity, human-like speech.

This system was built with accessibility in mind—aimed at helping visually impaired individuals, aiding people with reading difficulties, and providing automated audio for news broadcasting.

## The Solution & Core Pipeline:

- Deep Learning Architecture: Implemented a non-autoregressive acoustic model using Glow-TTS to generate mel-spectrograms from text, paired with a HiFi-GAN vocoder to convert those spectrograms into natural, high-fidelity audio waveforms.

- Custom Data Engineering: Overcame the lack of Nepali speech datasets by curating and preprocessing over 2,000+ multi-speaker audio samples from OpenSLR, plus custom recordings. Built a pipeline to resample audio (22.05 kHz) and romanize/normalize the text transcripts.

- Heavy Model Training: Utilized the Coqui TTS toolkit for model training on cloud GPUs. Pre-trained the Glow-TTS model for over 910,000 steps and the HiFi-GAN vocoder for 700,000 steps, followed by fine-tuning on a single speaker dataset for maximum naturalness.

- Interactive Web App: Built a user-friendly frontend interface using Gradio. The UI allows users to input text, record audio, automatically scrape news text (from Onlinekhabar), and generate real-time synthesized speech.

## Key Achievements & Performance:

- High Naturalness: Achieved an overall Mean Opinion Score (MOS) of **3.59/5.0** in subjective evaluations, with specific audio samples scoring as high as **4.07**, proving highly intelligible and natural-sounding output.

- Highly Optimized Inference: Engineered the system to be highly efficient, successfully achieving an inference rate of just **2 seconds per 10-word sentence** on a CPU—proving the model is lightweight enough to run without expensive dedicated GPU resources.

Core Tech Stack:

- AI/ML Frameworks: Python, Coqui TTS, Glow-TTS, HiFi-GAN
- Data Processing: Librosa (Audio), AI4Bharat Xlit (Transliteration/Romanization)
- Cloud & Hardware: Kaggle/Cloud GPUs, CUDA
- Frontend/UI: Bootstrap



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
