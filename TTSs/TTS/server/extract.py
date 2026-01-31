import sys
import os
from pathlib import Path
import argparse
import csv
import numpy as np
import torch
import json

from TTS.config import load_config
from TTS.utils.manage import ModelManager
from TTS.utils.synthesizer import Synthesizer

class BatchArgs:
    def __init__(self):
        self.config_path = ""
        self.model_path = ""
        self.speakers_file_path = None
        self.languages_file_path = None
        self.speaker_name_or_id = None
        self.language_name_or_id = None
        self.csv_file_path = "input_texts.csv"
        self.output_spectrogram_dir = "output_spectrograms"
        self.use_cuda = False

def extract_and_save_spectrograms(args: BatchArgs):
    print("Starting spectrogram extraction process...")
    
    if not Path(args.model_path).exists():
        print(f"ERROR: Model path not found: {args.model_path}")
        return
    if not Path(args.config_path).exists():
        print(f"ERROR: Config path not found: {args.config_path}")
        return
    if not Path(args.csv_file_path).exists():
        print(f"ERROR: CSV file path not found: {args.csv_file_path}")
        return

    script_dir = Path(__file__).parent
    models_json_path = script_dir / ".models.json"
    if not models_json_path.exists():
        print(f"Attempting to create a dummy .models.json at {models_json_path} for ModelManager.")
        try:
            with open(models_json_path, 'w') as f:
                json.dump({}, f)
        except Exception as e:
            print(f"Warning: Could not create dummy .models.json: {e}")
    
    print("Loading TTS model (this might take a moment)...")
    try:
        synthesizer = Synthesizer(
            tts_checkpoint=args.model_path,
            tts_config_path=args.config_path,
            tts_speakers_file=args.speakers_file_path,
            tts_languages_file=args.languages_file_path,
            vocoder_checkpoint=None,
            vocoder_config=None,
            encoder_checkpoint=None,
            encoder_config=None,
            use_cuda=args.use_cuda,
        )
    except Exception as e:
        print(f"ERROR: Failed to initialize Synthesizer: {e}")
        import traceback
        traceback.print_exc()
        return
        
    print("TTS model components loaded successfully.")

    tts_model = synthesizer.tts_model
    tokenizer = tts_model.tokenizer 
    device = next(tts_model.parameters()).device

    print(f"Using device: {device}")

    output_dir = Path(args.output_spectrogram_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"Spectrograms will be saved to: {output_dir}")

    speaker_id_for_inference = None
    language_id_for_inference = None # For model if it uses it explicitly
    language_name_for_tokenizer = None # For tokenizer

    # Speaker Setup
    if synthesizer.speaker_manager is not None: # Check if model is multi-speaker
        print(f"Multi-speaker model detected. Available speakers: {list(synthesizer.speaker_manager.name_to_id.keys())}")
        if args.speaker_name_or_id:
            try:
                # Try to get ID if name is provided, or use as ID if it's an int string
                if args.speaker_name_or_id.isdigit():
                    speaker_id_for_inference = int(args.speaker_name_or_id)
                    # Optional: Validate if this ID is in speaker_manager.id_to_name if you want
                    print(f"Using Speaker ID (numeric): {speaker_id_for_inference}")
                else:
                    speaker_id_for_inference = synthesizer.speaker_manager.get_speaker_id(args.speaker_name_or_id)
                    print(f"Using Speaker ID (from name '{args.speaker_name_or_id}'): {speaker_id_for_inference}")
            except ValueError:
                print(f"ERROR: Speaker name/ID '{args.speaker_name_or_id}' not found or invalid.")
                return
            except AttributeError: # Handle if speaker_manager is None but somehow args.speaker_name_or_id is set
                print(f"ERROR: Speaker manager not available, cannot use speaker '{args.speaker_name_or_id}'.")
                return
        elif tts_model.config.num_speakers > 0 and not tts_model.config.get("use_speaker_embedding", False): # Check if num_speakers > 0 but no specific speaker ID is expected
            # Some models might just have num_speakers set from data without expecting an ID at inference if not using speaker embeddings.
            # Or, it might expect a default. This case is tricky.
            # For GlowTTS, if `use_speaker_embedding` is false in config, 'g' is not used.
            if not tts_model.config.get("use_speaker_embedding", False): # Check specific GlowTTS config field
                 print("Model has speakers defined but use_speaker_embedding is false. Speaker ID might not be needed or will use a default.")
            else:
                 print("WARNING: Multi-speaker model, but no --speaker provided. Model might use a default or error.")
    elif args.speaker_name_or_id:
        print("WARNING: --speaker provided, but model does not appear to be multi-speaker or speaker_manager is not available.")


    # Language Setup
    if synthesizer.language_manager is not None: # Check if model is multi-lingual
        print(f"Multi-lingual model detected. Available languages: {list(synthesizer.language_manager.name_to_id.keys())}")
        if args.language_name_or_id:
            try:
                language_name_for_tokenizer = args.language_name_or_id # For tokenizer
                language_id_for_inference = synthesizer.language_manager.get_id(language_name_for_tokenizer) # For model if needed
                print(f"Using Language Name for tokenizer: '{language_name_for_tokenizer}'")
                print(f"Using Language ID for model (if applicable): {language_id_for_inference}")
            except ValueError:
                print(f"ERROR: Language NAME '{args.language_name_or_id}' not found.")
                return
        else:
            print("WARNING: Multi-lingual model, but no --language provided. Tokenizer/model might use a default or error.")
    elif args.language_name_or_id:
         print("WARNING: --language provided, but model does not appear to be multi-lingual or language_manager is not available.")


    try:
        with open(args.csv_file_path, 'r', encoding='utf-8') as csvfile:
            field_names_for_csv = ['name', 'text'] 
            reader = csv.DictReader(csvfile, fieldnames=field_names_for_csv, delimiter='|', restval='')

            for i, row in enumerate(reader):
                item_name = row['name'].strip()
                text_to_process = row['text'].strip()

                if not item_name:
                    print(f"Skipping row {i+1} due to empty 'name' field after stripping.")
                    continue
                if not text_to_process:
                    print(f"Skipping row {i+1} (item: '{item_name}') due to empty 'text' field after stripping.")
                    continue

                print(f"\nProcessing item [{i+1}]: {item_name}")
                print(f"  Text: {text_to_process[:100]}...")

                try:
                    input_ids = tokenizer.text_to_ids(text_to_process, language=language_name_for_tokenizer)
                except Exception as e:
                    print(f"  ERROR during tokenization for '{item_name}': {e}")
                    print("  Skipping this item.")
                    continue
                
                if not input_ids:
                    print(f"  WARNING: Tokenization resulted in empty input_ids for '{item_name}'. Skipping.")
                    continue
                
                text_inputs_torch = torch.LongTensor(input_ids).unsqueeze(0).to(device)
                current_x_length = torch.LongTensor([text_inputs_torch.shape[1]]).to(device)

                # --- Prepare aux_input dictionary ---
                current_aux_input = {"x_lengths": current_x_length} # Always include x_lengths

                if speaker_id_for_inference is not None and tts_model.config.get("use_speaker_embedding", False) : # Only add 'g' if model uses speaker embeddings
                    current_aux_input["g"] = torch.LongTensor([speaker_id_for_inference]).to(device)
                
                # Language ID for the model if it's explicitly used (less common for GlowTTS aux_input)
                # GlowTTS language handling is often via tokenizer or separate language embedding layers not always controlled by aux_input["language_id"]
                # if language_id_for_inference is not None and tts_model.config.get("num_languages", 0) > 1 and tts_model.config.get("use_language_embedding", False):
                #    current_aux_input["language_id"] = torch.LongTensor([language_id_for_inference]).to(device)
                # --- ---

                try:
                    with torch.no_grad():
                        outputs = tts_model.inference(text_inputs_torch, aux_input=current_aux_input)
                except Exception as e:
                    print(f"  ERROR during model inference for '{item_name}': {e}")
                    import traceback
                    traceback.print_exc()
                    print("  Skipping this item.")
                    continue

                spectrogram = None
                preferred_keys = ["mel_post", "model_outputs", "spec", "decoder_outputs"] # "model_outputs" is common for GlowTTS
                for key in preferred_keys:
                    if key in outputs:
                        spectrogram = outputs[key]
                        if key == "decoder_outputs":
                            print(f"  Note: Using '{key}', which might be a pre-postnet spectrogram.")
                        break
                
                if spectrogram is None:
                    print(f"  ERROR: Spectrogram key not found in model outputs for {item_name}.")
                    print(f"  Available keys in model output: {list(outputs.keys())}")
                    continue
                
                spectrogram_np = spectrogram.squeeze(0).cpu().numpy()

                safe_item_name = "".join(c if c.isalnum() or c in ['_', '-'] else '_' for c in item_name)
                spec_filename = output_dir / f"{safe_item_name}.npy"
                np.save(spec_filename, spectrogram_np)
                print(f"  Saved spectrogram: {spec_filename} (shape: {spectrogram_np.shape})")

    except FileNotFoundError:
        print(f"ERROR: CSV file not found at {args.csv_file_path}")
    except Exception as e:
        print(f"An unexpected error occurred during CSV processing: {e}")
        import traceback
        traceback.print_exc()

    print("\nBatch spectrogram extraction finished.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Batch extract spectrograms from text using a Coqui TTS model.")
    
    parser.add_argument("--config_path", type=str, required=True, help="Path to the TTS model config.json file.")
    parser.add_argument("--model_path", type=str, required=True, help="Path to the TTS model checkpoint .pth file.")
    
    parser.add_argument("--speakers_file_path", type=str, default=None, help="Optional: Path to speakers.json (if model uses it and it's not in config).")
    parser.add_argument("--languages_file_path", type=str, default=None, help="Optional: Path to languages.json (if model uses it and it's not in config).")
    
    parser.add_argument("--speaker", type=str, default=None, help="Speaker NAME or ID to use (for multi-speaker models). E.g., 'p225' or '1'.")
    parser.add_argument("--language", type=str, default=None, help="Language NAME to use for tokenizer and inference (for multi-lingual models). E.g., 'en'.")

    parser.add_argument("--csv_file", type=str, default="input_texts.csv", help="Path to input CSV (cols: 'name', 'text'). Default: input_texts.csv")
    parser.add_argument("--output_dir", type=str, default="output_spectrograms", help="Directory to save spectrograms. Default: output_spectrograms")

    parser.add_argument("--cuda", action="store_true", help="Use CUDA (GPU) if available.")

    cli_args = parser.parse_args()

    current_args = BatchArgs()
    current_args.config_path = cli_args.config_path
    current_args.model_path = cli_args.model_path
    current_args.speakers_file_path = cli_args.speakers_file_path
    current_args.languages_file_path = cli_args.languages_file_path
    current_args.speaker_name_or_id = cli_args.speaker
    current_args.language_name_or_id = cli_args.language 
    current_args.csv_file_path = cli_args.csv_file
    current_args.output_spectrogram_dir = cli_args.output_dir
    current_args.use_cuda = cli_args.cuda

    extract_and_save_spectrograms(current_args)