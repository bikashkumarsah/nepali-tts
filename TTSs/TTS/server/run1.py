import sys
import os
from pathlib import Path
import argparse # argparse is imported but not directly used to parse CLI args, Args class is used.
from threading import Lock
import io
import json
# from urllib.parse import parse_qs # Removed, was for MaryTTS /process
import requests # For transliteration
from TTS.config import load_config
from TTS.utils.manage import ModelManager
from TTS.utils.synthesizer import Synthesizer
from flask import Flask, render_template, request, send_file # render_template_string removed

# Initialize Flask app
script_dir = Path(__file__).parent
sys.path.append(str(script_dir))

# Create a mock args object with your desired settings
class Args:
    def __init__(self):
        self.list_models = False
        self.model_name = None # Kept for potential use in details or logging
        self.vocoder_name = None # Kept for potential use in details or logging
        self.config_path = "/Users/bikashkumarsah/Downloads/Defence-new/config.json"
        self.model_path = "/Users/bikashkumarsah/Downloads/Defence-new/checkpoint_970000.pth"
        self.vocoder_path = "/Users/bikashkumarsah/Downloads/Defence-new/checkpoint_720000.pth"
        self.vocoder_config_path = "/Users/bikashkumarsah/Downloads/Defence-new/vocoder_config.json"
        self.speakers_file_path = None
        self.port = 5004 # Default port for this TTS server
        self.use_cuda = False
        self.debug = False
        self.show_details = True

    def __dict__(self):
        return {
            'list_models': self.list_models,
            'model_name': self.model_name,
            'vocoder_name': self.vocoder_name,
            'config_path': self.config_path,
            'model_path': self.model_path,
            'vocoder_path': self.vocoder_path,
            'vocoder_config_path': self.vocoder_config_path,
            'speakers_file_path': self.speakers_file_path,
            'port': self.port,
            'use_cuda': self.use_cuda,
            'debug': self.debug,
            'show_details': self.show_details
        }

# Initialize Flask app
app = Flask(__name__,
           template_folder=os.path.join(script_dir, 'templates'))

# Set up the args
args = Args()

# Set up the model manager
models_json_path = script_dir / "../.models.json"
if not models_json_path.exists():
    print(f"Warning: .models.json not found at {models_json_path}. ModelManager might not function fully for pre-trained models.")
    try:
        models_json_path.parent.mkdir(parents=True, exist_ok=True)
        with open(models_json_path, 'w') as f:
            json.dump({}, f)
        print(f"Created a dummy .models.json at {models_json_path}")
    except Exception as e:
        print(f"Could not create dummy .models.json: {e}")

manager = ModelManager(models_json_path)

# Load models
synthesizer = Synthesizer(
    tts_checkpoint=args.model_path,
    tts_config_path=args.config_path,
    tts_speakers_file=args.speakers_file_path,
    tts_languages_file=None,
    vocoder_checkpoint=args.vocoder_path,
    vocoder_config=args.vocoder_config_path,
    encoder_checkpoint="",
    encoder_config="",
    use_cuda=args.use_cuda,
)

# Set up model attributes
use_multi_speaker = hasattr(synthesizer.tts_model, "num_speakers") and (
    synthesizer.tts_model.num_speakers > 1 or synthesizer.tts_speakers_file is not None
)
speaker_manager = getattr(synthesizer.tts_model, "speaker_manager", None)

use_multi_language = hasattr(synthesizer.tts_model, "num_languages") and (
    synthesizer.tts_model.num_languages > 1 or synthesizer.tts_languages_file is not None
)
language_manager = getattr(synthesizer.tts_model, "language_manager", None)

use_gst = synthesizer.tts_config.get("use_gst", False)

def style_wav_uri_to_dict(style_wav: str):
    if style_wav:
        if os.path.isfile(style_wav) and style_wav.endswith(".wav"):
            return style_wav
        try:
            style_wav_dict = json.loads(style_wav)
            return style_wav_dict
        except json.JSONDecodeError:
            print(f"Warning: Could not decode style_wav JSON: {style_wav}")
            return None
    return None

def transliterate_text(text: str):
    """Transliterates the given text using an external service."""
    transliteration_url = "http://127.0.0.1:5000/transliterate" # Your transliteration server URL
    try:
        response = requests.post(transliteration_url, json={"text": text})
        response.raise_for_status()
        data = response.json()
        return data.get('transliterated')
    except requests.exceptions.RequestException as e:
         print(f"Error during transliteration request: {e}")
         return None
    except json.JSONDecodeError as e:
        print(f"Error decoding JSON response from transliteration service: {e}")
        return None

@app.route("/")
def index():
    return render_template(
        "index.html",
        show_details=args.show_details,
        use_multi_speaker=use_multi_speaker,
        use_multi_language=use_multi_language,
        speaker_ids=speaker_manager.name_to_id if speaker_manager is not None else None,
        language_ids=language_manager.name_to_id if language_manager is not None else None,
        use_gst=use_gst,
    )

@app.route("/details")
def details():
    model_config_obj = None
    vocoder_config_obj = None

    if args.config_path and os.path.isfile(args.config_path):
        model_config_obj = load_config(args.config_path)
    elif args.model_name: # Fallback if model_name is set (less likely with current Args setup)
        print(f"Warning: config_path '{args.config_path}' not found or not a file. Attempting to use model_name '{args.model_name}' (if logic were fully ported).")
        # Original server.py logic for model_name would go here if needed
        # For this script, primarily relying on explicit paths in Args.

    if args.vocoder_config_path and os.path.isfile(args.vocoder_config_path):
        vocoder_config_obj = load_config(args.vocoder_config_path)
    elif args.vocoder_name: # Fallback
        print(f"Warning: vocoder_config_path '{args.vocoder_config_path}' not found. Attempting to use vocoder_name '{args.vocoder_name}' (if logic were fully ported).")

    return render_template(
        "details.html",
        show_details=args.show_details,
        model_config=model_config_obj,
        vocoder_config=vocoder_config_obj,
        args=args.__dict__(),
    )

lock = Lock()

@app.route("/api/tts", methods=["GET", "POST"])
def tts():
    with lock:
        text = request.headers.get("text") or request.values.get("text", "")
        speaker_idx = request.headers.get("speaker-id") or request.values.get("speaker_id", "")
        language_idx = request.headers.get("language-id") or request.values.get("language_id", "")
        style_wav_input = request.headers.get("style-wav") or request.values.get("style_wav", "")
        style_wav = style_wav_uri_to_dict(style_wav_input)

        if text:
            print(f" > Original model input: {text}")
            transliterated_text_result = transliterate_text(text)
            if transliterated_text_result is not None:
                text = transliterated_text_result
                print(f" > Transliterated model input: {text}")
            else:
                print(f" > Proceeding with original text as transliteration failed or returned None.")
        else:
            print(f" > Model input (empty): {text}")

        print(f" > Speaker Idx: {speaker_idx}")
        print(f" > Language Idx: {language_idx}")
        print(f" > Style WAV input: {style_wav_input}")

        wavs = synthesizer.tts(text, speaker_name=speaker_idx, language_name=language_idx, style_wav=style_wav)
        out = io.BytesIO()
        synthesizer.save_wav(wavs, out)
    return send_file(out, mimetype="audio/wav")

# MaryTTS compatibility layer has been removed.

# if __name__ == "__main__":
#     template_dir = Path(app.template_folder)
#     template_dir.mkdir(parents=True, exist_ok=True)
    
#     index_html_path = template_dir / "index.html"
#     if not index_html_path.exists():
#         with open(index_html_path, "w") as f:
#             f.write("""
#             <!DOCTYPE html>
#             <html>
#             <head><title>TTS Server</title></head>
#             <body>
#                 <h1>TTS Server (run_tts.py)</h1>
#                 <p>Basic TTS server is running.</p>
#                 <p>Show Details: {{ show_details }}</p>
#                 <p>Use Multi-Speaker: {{ use_multi_speaker }}</p>
#                 {% if speaker_ids %}
#                     <p>Speaker IDs: {{ speaker_ids }}</p>
#                 {% endif %}
#                 <p>Use Multi-Language: {{ use_multi_language }}</p>
#                 {% if language_ids %}
#                     <p>Language IDs: {{ language_ids }}</p>
#                 {% endif %}
#                 <p>Use GST: {{ use_gst }}</p>
                
#                 <h2>Test TTS API</h2>
#                 <p>This API supports transliteration before synthesis if a transliteration service is available.</p>
#                 <form action="/api/tts" method="get" target="_blank">
#                     <label for="text">Text:</label>
#                     <input type="text" id="text" name="text" value="Hello world, this is a test." style="width: 300px;">
#                     <br><br>
#                     <label for="speaker_id">Speaker ID (if multi-speaker model):</label>
#                     <input type="text" id="speaker_id" name="speaker_id" value="">
#                     <br><br>
#                     <label for="language_id">Language ID (if multi-language model):</label>
#                     <input type="text" id="language_id" name="language_id" value="">
#                     <br><br>
#                     <label for="style_wav">Style WAV (path or JSON string for GST):</label>
#                     <input type="text" id="style_wav" name="style_wav" value="" style="width: 300px;">
#                     <br><br>
#                     <input type="submit" value="Get TTS Audio">
#                 </form>
#                 {% if show_details %}
#                     <p><a href="/details">View Model Details</a></p>
#                 {% endif %}
#             </body>
#             </html>
#             """)
#         print(f"Created dummy {index_html_path}")

#     details_html_path = template_dir / "details.html"
#     if not details_html_path.exists():
#         with open(details_html_path, "w") as f:
#             f.write("""
#             <!DOCTYPE html>
#             <html>
#             <head><title>Model Details</title></head>
#             <body>
#                 <h1>Model Details (run_tts.py)</h1>
#                 <h2>Arguments (from Args class):</h2>
#                 <pre>{{ args | tojson(indent=4) }}</pre>
#                 <h2>TTS Model Config:</h2>
#                 <pre>{{ model_config | tojson(indent=4) }}</pre>
#                 <h2>Vocoder Config:</h2>
#                 <pre>{{ vocoder_config | tojson(indent=4) }}</pre>
#                 <p><a href="/">Back to Home</a></p>
#             </body>
#             </html>
#             """)
#         print(f"Created dummy {details_html_path}")
        
#     print(f"Starting TTS server on http://localhost:{args.port}")
#     print(f"Ensure your transliteration server is running at http://127.0.0.1:5000/transliterate")
#     app.run(debug=args.debug, host="0.0.0.0", port=args.port) # Changed host to 0.0.0.0 for broader accessibility if needed

def main():
    app.run(debug=args.debug, host="0.0.0.0", port=args.port)


if __name__ == "__main__":
    main()
