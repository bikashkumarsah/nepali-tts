from flask import Flask, request, render_template, jsonify
from ai4bharat.transliteration import XlitEngine

app = Flask(__name__)

# Initialize engines
# We initialize only for Nepali (ne) as requested.
SUPPORTED_LANGUAGES = ["ne"]

print("Initializing Transliteration Models... This may take a while.")
try:
    # Engine for English -> Indic
    engine_en_indic = XlitEngine(SUPPORTED_LANGUAGES, beam_width=10)
except Exception as e:
    print(f"Error initializing en_indic model: {e}")
    engine_en_indic = None

try:
    # Engine for Indic -> English (Reverse)
    # src_script_type="indic" enables reverse transliteration
    engine_indic_en = XlitEngine(src_script_type="indic", beam_width=10, rescore=False)
    print("Models initialization attempt finished.")
except Exception as e:
    print(f"Error initializing indic_en model: {e}")
    engine_indic_en = None

@app.route('/')
def index():
    languages = {
        "ne": "Nepali"
    }
    return render_template('index.html', languages=languages)

@app.route('/transliterate', methods=['POST'])
def transliterate_text():
    # Engines are checked during usage
    pass

    data = request.json
    text = data.get('text', '')
    lang_code = data.get('language', 'ne')
    
    direction = data.get('direction', 'auto')

    # Auto-detect direction if not explicitly provided or provided as 'auto'
    if direction == 'auto':
        # Check for Devanagari characters
        if any('\u0900' <= char <= '\u097f' for char in text):
            direction = 'indic2en'
        else:
            direction = 'en2indic'

    # Handle user's "na" code for Nepali
    if lang_code == 'na':
        lang_code = 'ne'

    try:
        if direction == 'en2indic':
            # English to Indic
            if engine_en_indic:
                output = engine_en_indic.translit_sentence(text, lang_code=lang_code)
                result = output.get(lang_code, '')
            else:
                # Fallback if engine failed to load
                result = text
        else:
            # Indic to English
            if engine_indic_en:
                # Using translit_sentence as requested by user snippet
                output = engine_indic_en.translit_sentence(text, lang_code=lang_code)
                # The output format for reverse might be a string or dict depending on version.
                # Based on user snippet 'print(out)', let's assume it returns the result directly or in a dict.
                # Usually XlitEngine returns a dict {lang_code: result} for translit_sentence.
                if isinstance(output, dict):
                    result = output.get(lang_code, output)
                else:
                    result = output
            else:
                # Fallback if engine failed to load
                result = text

        return jsonify({'result': result})
    except Exception as e:
        return jsonify({'error': str(e)}), 400

if __name__ == '__main__':
    app.run(debug=False, port=5004)
