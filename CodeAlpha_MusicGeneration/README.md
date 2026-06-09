# CodeAlpha Music Generation with AI

Task 3 from the CodeAlpha Artificial Intelligence internship.

## What This Project Does

This project generates a short melody using a tiny note-level RNN. The model learns simple note patterns from a small MIDI-style dataset, creates a new note sequence, converts it into a MIDI file, and lets the user play a browser preview.

This is an internship-level version of the task. It keeps the deep learning idea understandable without requiring TensorFlow, PyTorch, or a GPU.

## How The Flow Works

1. Training songs are stored in `data/training_songs.json`.
2. The app reads the note sequences from the dataset.
3. The notes are cleaned and converted into a vocabulary.
4. A small RNN trains on the note sequences.
5. The user selects a seed note, melody length, and creativity level.
6. The RNN predicts the next note repeatedly to generate a new melody.
7. The generated sequence is converted into a `.mid` file.
8. The frontend displays the notes, plays a preview using Web Audio, and provides a MIDI download link.

## Tech Stack

- Python
- Flask
- HTML, CSS, JavaScript
- Pure Python tiny RNN
- MIDI file generation
- Pytest

## Project Structure

```text
CodeAlpha_MusicGeneration/
  app.py
  requirements.txt
  README.md
  data/
    training_songs.json
  services/
    music_model.py
    midi_writer.py
  static/
    css/
      style.css
    generated/
    js/
      app.js
  templates/
    index.html
  tests/
    test_app.py
    test_midi_writer.py
    test_music_model.py
```

## Setup

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

Run the app:

```powershell
python app.py
```

Open:

```text
http://127.0.0.1:5000
```

## Run Tests

```powershell
pytest
```

## Demo Checklist

For your CodeAlpha submission video, show:

- The training dataset in `data/training_songs.json`
- The RNN code in `services/music_model.py`
- Running the Flask app
- Generating a melody
- Playing the preview
- Downloading the MIDI file
- Running the tests

## Task 3 Criteria

- Collect MIDI-style music note data: done in `data/training_songs.json`
- Preprocess notes into sequences: done in `services/music_model.py`
- Build an RNN model: done with `TinyRNNMusicGenerator`
- Generate new music sequences: done through the `/generate` route
- Convert generated notes to MIDI: done in `services/midi_writer.py`
- Play or save the output: browser preview and MIDI download are included

## Limitations

- The dataset is small, so the generated music is simple.
- The model is intentionally lightweight for easy setup and explanation.
- The browser preview uses Web Audio; the downloadable file is the real MIDI output.
