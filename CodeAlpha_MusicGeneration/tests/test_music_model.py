from pathlib import Path

import pytest

from services.music_model import (
    MusicModelError,
    TinyRNNMusicGenerator,
    clean_note,
    load_training_songs,
)


DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "training_songs.json"


def test_load_training_songs_reads_dataset():
    songs = load_training_songs(DATA_FILE)

    assert len(songs) >= 5
    assert songs[0].title
    assert len(songs[0].notes) > 4


def test_clean_note_formats_notes():
    assert clean_note(" c4 ") == "C4"
    assert clean_note("rest") == "REST"
    assert clean_note("bad") == ""


def test_generator_creates_requested_number_of_notes():
    songs = load_training_songs(DATA_FILE)
    generator = TinyRNNMusicGenerator(songs, hidden_size=8, learning_rate=0.04)
    generator.train(epochs=3)

    result = generator.generate(seed_note="C4", length=12, temperature=0.8)

    assert len(result.notes) == 12
    assert result.seed_note == "C4"
    assert all(note in generator.vocab for note in result.notes)


def test_generator_rejects_invalid_length():
    songs = load_training_songs(DATA_FILE)
    generator = TinyRNNMusicGenerator(songs, hidden_size=8)

    with pytest.raises(MusicModelError, match="Length"):
        generator.generate(length=2)
