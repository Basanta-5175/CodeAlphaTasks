from pathlib import Path
from uuid import uuid4

from flask import Flask, jsonify, render_template, request, url_for

from services.midi_writer import MidiWriterError, write_midi
from services.music_model import MusicModelError, build_generator


app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "data" / "training_songs.json"
GENERATED_DIR = BASE_DIR / "static" / "generated"

music_generator = build_generator(DATA_FILE)


@app.get("/")
def index():
    seed_notes = [note for note in music_generator.vocab if note != "REST"]
    return render_template(
        "index.html",
        songs=music_generator.songs,
        seed_notes=seed_notes,
        trained_epochs=music_generator.trained_epochs,
        vocab_size=len(music_generator.vocab),
    )


@app.post("/generate")
def generate_music():
    data = request.get_json(silent=True) or request.form

    seed_note = data.get("seed_note", "C4")
    length = parse_int(data.get("length", 32), default=32)
    temperature = parse_float(data.get("temperature", 0.9), default=0.9)

    try:
        result = music_generator.generate(
            seed_note=seed_note,
            length=length,
            temperature=temperature,
        )
        filename = f"generated_music_{uuid4().hex[:10]}.mid"
        midi_file = GENERATED_DIR / filename
        write_midi(result.notes, midi_file)
    except (MusicModelError, MidiWriterError) as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400
    except Exception:
        return jsonify({"ok": False, "error": "Unexpected music generation error."}), 500

    return jsonify(
        {
            "ok": True,
            "notes": result.notes,
            "seed_note": result.seed_note,
            "temperature": result.temperature,
            "model_type": result.model_type,
            "midi_url": url_for("static", filename=f"generated/{filename}"),
        }
    )


def parse_int(value, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def parse_float(value, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


if __name__ == "__main__":
    app.run(debug=True)
