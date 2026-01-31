import sys
import os
from pathlib import Path
import argparse
from threading import Lock
import io
import json
from urllib.parse import parse_qs
from TTS.config import load_config
from TTS.utils.manage import ModelManager
from TTS.utils.synthesizer import Synthesizer
from flask import Flask, render_template, render_template_string, request, send_file

# Initialize Flask app
script_dir = Path(__file__).parent
sys.path.append(str(script_dir))

# Create a mock args object with your desired settings
class Args:
    def __init__(self):
        self.list_models = False
        self.model_name = None
        self.vocoder_name = None
        self.config_path = "/Users/bikashkumarsah/Downloads/Defence-new/config.json"
        self.model_path = "/Users/bikashkumarsah/Downloads/Defence-new/checkpoint_970000.pth"
        self.vocoder_path = "/Users/bikashkumarsah/Downloads/Defence-new/checkpoint_720000.pth"
        self.vocoder_config_path = "/Users/bikashkumarsah/Downloads/Defence-new/vocoder_config.json"
        self.speakers_file_path = None
        self.port = 5002
        self.use_cuda = False
        self.debug = False
        self.show_details = True

    def __dict__(self):
        return self.__dict__

# Now import the necessary components from the original script
from TTS.utils.manage import ModelManager
from TTS.utils.synthesizer import Synthesizer
from flask import Flask, render_template, render_template_string, request, send_file

# Initialize Flask app
app = Flask(__name__, 
           template_folder=os.path.join(script_dir, 'templates'))  # Make sure the templates directory path is correct

# Set up the args
args = Args()

# Set up the model manager (adjust path as needed)
path = script_dir / "../.models.json"
manager = ModelManager(path)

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

# Define the style_wav_uri_to_dict function
def style_wav_uri_to_dict(style_wav):
    if style_wav:
        if os.path.isfile(style_wav) and style_wav.endswith(".wav"):
            return style_wav
        style_wav = json.loads(style_wav)
        return style_wav
    return None

# Define routes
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
    if args.config_path is not None and os.path.isfile(args.config_path):
        model_config = load_config(args.config_path)
    else:
        if args.model_name is not None:
            model_config = load_config(args.config_path)
        else:
            model_config = load_config(args.config_path)

    if args.vocoder_config_path is not None and os.path.isfile(args.vocoder_config_path):
        vocoder_config = load_config(args.vocoder_config_path)
    else:
        if args.vocoder_name is not None:
            vocoder_config = load_config(args.vocoder_config_path)
        else:
            vocoder_config = load_config(args.vocoder_config_path)

    return render_template(
        "details.html",
        show_details=args.show_details,
        model_config=model_config,
        vocoder_config=vocoder_config,
        args=args.__dict__,
    )

lock = Lock()

@app.route("/api/tts", methods=["GET", "POST"])
def tts():
    with lock:
        text = request.headers.get("text") or request.values.get("text", "")
        speaker_idx = request.headers.get("speaker-id") or request.values.get("speaker_id", "")
        language_idx = request.headers.get("language-id") or request.values.get("language_id", "")
        style_wav = request.headers.get("style-wav") or request.values.get("style_wav", "")
        style_wav = style_wav_uri_to_dict(style_wav)

        print(f" > Model input: {text}")
        print(f" > Speaker Idx: {speaker_idx}")
        print(f" > Language Idx: {language_idx}")
        wavs = synthesizer.tts(text, speaker_name=speaker_idx, language_name=language_idx, style_wav=style_wav)
        out = io.BytesIO()
        synthesizer.save_wav(wavs, out)
    return send_file(out, mimetype="audio/wav")

# Run the server
if __name__ == "__main__":
    app.run(debug=args.debug, host="::", port=args.port)