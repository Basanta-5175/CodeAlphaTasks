import logging

from flask import Flask, jsonify, render_template, request, send_file

from src.speech import SpeechError, synthesize_speech
from src.translator import (
    LANGUAGES,
    TARGET_LANGUAGES,
    TranslationError,
    get_translation_history,
    translate_text,
)


app = Flask(__name__)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger(__name__)


@app.get("/")
def index():
    return render_template(
        "index.html",
        source_languages=LANGUAGES,
        target_languages=TARGET_LANGUAGES,
    )


@app.post("/translate")
def translate():
    data = request.get_json(silent=True) or request.form
    text = data.get("text", "")
    source = data.get("source", "en")
    target = data.get("target", "es")

    logger.info(
        "Backend received translation request input_text=%r source=%s target=%s",
        text,
        source,
        target,
    )

    try:
        result = translate_text(text, source, target)
    except TranslationError as exc:
        logger.warning("Translation request rejected: %s", exc)
        return jsonify({"ok": False, "error": str(exc)}), 400
    except Exception as exc:
        logger.exception("Unexpected translation service error: %s", exc)
        return jsonify({"ok": False, "error": "Unexpected translation service error."}), 500

    return jsonify(
        {
            "ok": True,
            "original_text": result.original_text,
            "translated_text": result.translated_text,
            "source_language": result.source_language,
            "target_language": result.target_language,
            "detected_language": result.detected_language,
            "confidence": result.confidence,
            "provider": result.provider,
            "attempts": [
                {
                    "provider": attempt.provider,
                    "success": attempt.success,
                    "attempt_number": attempt.attempt_number,
                    "error": attempt.error,
                }
                for attempt in result.attempts
            ],
        }
    )


@app.get("/history")
def history():
    return jsonify({"ok": True, "history": get_translation_history()})


@app.post("/speak")
def speak():
    data = request.get_json(silent=True) or request.form
    text = data.get("text", "")
    language = data.get("language", "")

    logger.info(
        "Backend received speech request input_text=%r language=%s",
        text,
        language,
    )

    try:
        audio = synthesize_speech(text, language)
    except SpeechError as exc:
        logger.warning("Speech request rejected: %s", exc)
        return jsonify({"ok": False, "error": str(exc)}), 400
    except Exception as exc:
        logger.exception("Unexpected speech service error: %s", exc)
        return jsonify({"ok": False, "error": "Unexpected speech service error."}), 500

    return send_file(
        audio,
        mimetype="audio/mpeg",
        as_attachment=False,
        download_name="translation.mp3",
    )


if __name__ == "__main__":
    app.run(debug=True)
