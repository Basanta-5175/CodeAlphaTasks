import json
import math
import random
from dataclasses import dataclass
from pathlib import Path


DEFAULT_EPOCHS = 120
DEFAULT_HIDDEN_SIZE = 18
DEFAULT_LEARNING_RATE = 0.045


class MusicModelError(Exception):
    """Raised when the music model cannot generate a sequence."""


@dataclass
class TrainingSong:
    title: str
    style: str
    notes: list[str]


@dataclass
class GeneratedMusic:
    notes: list[str]
    seed_note: str
    temperature: float
    model_type: str


class TinyRNNMusicGenerator:
    """Small note-level RNN for internship-friendly music generation."""

    def __init__(
        self,
        songs: list[TrainingSong],
        hidden_size: int = DEFAULT_HIDDEN_SIZE,
        learning_rate: float = DEFAULT_LEARNING_RATE,
        seed: int = 21,
    ):
        if not songs:
            raise MusicModelError("No training songs were provided.")

        self.songs = songs
        self.hidden_size = hidden_size
        self.learning_rate = learning_rate
        self.random = random.Random(seed)
        self.vocab = build_vocabulary(songs)
        self.note_to_index = {note: index for index, note in enumerate(self.vocab)}
        self.index_to_note = {index: note for note, index in self.note_to_index.items()}
        self.trained_epochs = 0

        vocab_size = len(self.vocab)
        self.wxh = random_matrix(hidden_size, vocab_size, self.random)
        self.whh = random_matrix(hidden_size, hidden_size, self.random)
        self.why = random_matrix(vocab_size, hidden_size, self.random)
        self.bh = [0.0 for _ in range(hidden_size)]
        self.by = [0.0 for _ in range(vocab_size)]

    def train(self, epochs: int = DEFAULT_EPOCHS) -> None:
        for _ in range(epochs):
            for song in self.songs:
                self._train_sequence(song.notes)
            self.trained_epochs += 1

    def generate(
        self,
        seed_note: str = "C4",
        length: int = 32,
        temperature: float = 0.9,
    ) -> GeneratedMusic:
        if length < 4 or length > 96:
            raise MusicModelError("Length must be between 4 and 96 notes.")

        temperature = max(0.2, min(float(temperature), 1.8))
        seed_note = clean_note(seed_note)
        if seed_note not in self.note_to_index or seed_note == "REST":
            seed_note = first_playable_note(self.vocab)

        current_index = self.note_to_index[seed_note]
        hidden_state = [0.0 for _ in range(self.hidden_size)]
        notes = [seed_note]

        for _ in range(length - 1):
            hidden_state, output_scores = self._forward_step(current_index, hidden_state)
            probabilities = softmax(output_scores, temperature)
            current_index = sample_index(probabilities, self.random)
            notes.append(self.index_to_note[current_index])

        return GeneratedMusic(
            notes=notes,
            seed_note=seed_note,
            temperature=temperature,
            model_type="Tiny note-level RNN",
        )

    def _forward_step(
        self,
        input_index: int,
        previous_hidden: list[float],
    ) -> tuple[list[float], list[float]]:
        hidden = []
        for hidden_index in range(self.hidden_size):
            value = self.wxh[hidden_index][input_index] + self.bh[hidden_index]
            value += sum(
                self.whh[hidden_index][j] * previous_hidden[j]
                for j in range(self.hidden_size)
            )
            hidden.append(math.tanh(value))

        output_scores = []
        for output_index in range(len(self.vocab)):
            value = self.by[output_index]
            value += sum(
                self.why[output_index][j] * hidden[j]
                for j in range(self.hidden_size)
            )
            output_scores.append(value)

        return hidden, output_scores

    def _train_sequence(self, notes: list[str]) -> None:
        note_indexes = [self.note_to_index[note] for note in notes if note in self.note_to_index]
        if len(note_indexes) < 2:
            return

        caches = []
        hidden = [0.0 for _ in range(self.hidden_size)]

        for input_index, target_index in zip(note_indexes, note_indexes[1:]):
            previous_hidden = hidden[:]
            hidden, output_scores = self._forward_step(input_index, previous_hidden)
            probabilities = softmax(output_scores)
            caches.append((input_index, target_index, previous_hidden, hidden, probabilities))

        self._backward(caches)

    def _backward(self, caches: list[tuple[int, int, list[float], list[float], list[float]]]) -> None:
        vocab_size = len(self.vocab)
        d_wxh = zero_matrix(self.hidden_size, vocab_size)
        d_whh = zero_matrix(self.hidden_size, self.hidden_size)
        d_why = zero_matrix(vocab_size, self.hidden_size)
        d_bh = [0.0 for _ in range(self.hidden_size)]
        d_by = [0.0 for _ in range(vocab_size)]
        d_hidden_next = [0.0 for _ in range(self.hidden_size)]

        for input_index, target_index, previous_hidden, hidden, probabilities in reversed(caches):
            d_output = probabilities[:]
            d_output[target_index] -= 1.0

            for output_index in range(vocab_size):
                d_by[output_index] += d_output[output_index]
                for hidden_index in range(self.hidden_size):
                    d_why[output_index][hidden_index] += d_output[output_index] * hidden[hidden_index]

            d_hidden = []
            for hidden_index in range(self.hidden_size):
                value = d_hidden_next[hidden_index]
                value += sum(
                    self.why[output_index][hidden_index] * d_output[output_index]
                    for output_index in range(vocab_size)
                )
                d_hidden.append(value)

            d_raw_hidden = [
                (1 - hidden[i] * hidden[i]) * d_hidden[i]
                for i in range(self.hidden_size)
            ]

            for hidden_index in range(self.hidden_size):
                d_bh[hidden_index] += d_raw_hidden[hidden_index]
                d_wxh[hidden_index][input_index] += d_raw_hidden[hidden_index]
                for previous_index in range(self.hidden_size):
                    d_whh[hidden_index][previous_index] += (
                        d_raw_hidden[hidden_index] * previous_hidden[previous_index]
                    )

            d_hidden_next = []
            for previous_index in range(self.hidden_size):
                value = sum(
                    self.whh[hidden_index][previous_index] * d_raw_hidden[hidden_index]
                    for hidden_index in range(self.hidden_size)
                )
                d_hidden_next.append(value)

        self._apply_gradients(d_wxh, d_whh, d_why, d_bh, d_by)

    def _apply_gradients(
        self,
        d_wxh: list[list[float]],
        d_whh: list[list[float]],
        d_why: list[list[float]],
        d_bh: list[float],
        d_by: list[float],
    ) -> None:
        for i in range(self.hidden_size):
            self.bh[i] -= self.learning_rate * clip(d_bh[i])
            for j in range(len(self.vocab)):
                self.wxh[i][j] -= self.learning_rate * clip(d_wxh[i][j])
            for j in range(self.hidden_size):
                self.whh[i][j] -= self.learning_rate * clip(d_whh[i][j])

        for i in range(len(self.vocab)):
            self.by[i] -= self.learning_rate * clip(d_by[i])
            for j in range(self.hidden_size):
                self.why[i][j] -= self.learning_rate * clip(d_why[i][j])


def load_training_songs(data_file: Path) -> list[TrainingSong]:
    if not data_file.exists():
        raise MusicModelError(f"Training data not found: {data_file}")

    data = json.loads(data_file.read_text(encoding="utf-8"))
    songs = []

    for item in data.get("songs", []):
        notes = [clean_note(note) for note in item.get("notes", [])]
        notes = [note for note in notes if note]
        if len(notes) < 2:
            continue

        songs.append(
            TrainingSong(
                title=(item.get("title") or "Untitled").strip(),
                style=(item.get("style") or "unknown").strip(),
                notes=notes,
            )
        )

    if not songs:
        raise MusicModelError("No usable songs found in the training data.")

    return songs


def build_generator(data_file: Path, epochs: int = DEFAULT_EPOCHS) -> TinyRNNMusicGenerator:
    songs = load_training_songs(data_file)
    generator = TinyRNNMusicGenerator(songs)
    generator.train(epochs=epochs)
    return generator


def build_vocabulary(songs: list[TrainingSong]) -> list[str]:
    notes = sorted({note for song in songs for note in song.notes})
    if "REST" in notes:
        notes.remove("REST")
        notes.append("REST")
    return notes


def clean_note(note: str) -> str:
    note = (note or "").strip().upper()
    if note == "REST":
        return note
    if len(note) < 2:
        return ""

    name = note[:-1]
    octave = note[-1]
    allowed_names = {"A", "A#", "AB", "B", "C", "C#", "CB", "D", "D#", "DB", "E", "F", "F#", "FB", "G", "G#", "GB"}
    if name not in allowed_names or not octave.isdigit():
        return ""
    return f"{name}{octave}"


def first_playable_note(vocab: list[str]) -> str:
    for note in vocab:
        if note != "REST":
            return note
    raise MusicModelError("Vocabulary does not contain playable notes.")


def random_matrix(rows: int, cols: int, rng: random.Random) -> list[list[float]]:
    return [[rng.uniform(-0.08, 0.08) for _ in range(cols)] for _ in range(rows)]


def zero_matrix(rows: int, cols: int) -> list[list[float]]:
    return [[0.0 for _ in range(cols)] for _ in range(rows)]


def softmax(values: list[float], temperature: float = 1.0) -> list[float]:
    temperature = max(0.01, temperature)
    scaled = [value / temperature for value in values]
    max_value = max(scaled)
    exponents = [math.exp(value - max_value) for value in scaled]
    total = sum(exponents)
    return [value / total for value in exponents]


def sample_index(probabilities: list[float], rng: random.Random) -> int:
    target = rng.random()
    total = 0.0
    for index, probability in enumerate(probabilities):
        total += probability
        if target <= total:
            return index
    return len(probabilities) - 1


def clip(value: float, limit: float = 5.0) -> float:
    return max(-limit, min(limit, value))
