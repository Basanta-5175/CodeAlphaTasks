from pathlib import Path


TICKS_PER_BEAT = 480
NOTE_NAMES = {
    "C": 0,
    "C#": 1,
    "DB": 1,
    "D": 2,
    "D#": 3,
    "EB": 3,
    "E": 4,
    "F": 5,
    "F#": 6,
    "GB": 6,
    "G": 7,
    "G#": 8,
    "AB": 8,
    "A": 9,
    "A#": 10,
    "BB": 10,
    "B": 11,
}


class MidiWriterError(Exception):
    """Raised when MIDI output cannot be created."""


def write_midi(notes: list[str], output_file: Path, bpm: int = 110) -> Path:
    if not notes:
        raise MidiWriterError("Cannot create MIDI from an empty note sequence.")

    output_file.parent.mkdir(parents=True, exist_ok=True)
    tempo = int(60_000_000 / bpm)
    track = bytearray()

    track.extend(encode_variable_length(0))
    track.extend(b"\xff\x51\x03")
    track.extend(tempo.to_bytes(3, "big"))

    track.extend(encode_variable_length(0))
    track.extend(bytes([0xC0, 0]))

    waiting_ticks = 0
    for note in notes:
        midi_note = note_to_midi_number(note)
        duration = TICKS_PER_BEAT

        if midi_note is None:
            waiting_ticks += duration
            continue

        track.extend(encode_variable_length(waiting_ticks))
        track.extend(bytes([0x90, midi_note, 72]))
        track.extend(encode_variable_length(duration))
        track.extend(bytes([0x80, midi_note, 0]))
        waiting_ticks = 0

    track.extend(encode_variable_length(waiting_ticks))
    track.extend(b"\xff\x2f\x00")

    header = b"MThd" + (6).to_bytes(4, "big")
    header += (0).to_bytes(2, "big")
    header += (1).to_bytes(2, "big")
    header += TICKS_PER_BEAT.to_bytes(2, "big")

    track_chunk = b"MTrk" + len(track).to_bytes(4, "big") + bytes(track)
    output_file.write_bytes(header + track_chunk)
    return output_file


def note_to_midi_number(note: str) -> int | None:
    note = (note or "").strip().upper()
    if note == "REST":
        return None
    if len(note) < 2:
        raise MidiWriterError(f"Invalid note: {note}")

    name = note[:-1]
    octave_text = note[-1]
    if name not in NOTE_NAMES or not octave_text.isdigit():
        raise MidiWriterError(f"Invalid note: {note}")

    octave = int(octave_text)
    return 12 * (octave + 1) + NOTE_NAMES[name]


def encode_variable_length(value: int) -> bytes:
    if value < 0:
        raise MidiWriterError("MIDI delta time cannot be negative.")

    buffer = value & 0x7F
    value >>= 7
    bytes_out = [buffer]

    while value:
        buffer = (value & 0x7F) | 0x80
        bytes_out.insert(0, buffer)
        value >>= 7

    return bytes(bytes_out)
