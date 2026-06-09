from services.midi_writer import encode_variable_length, note_to_midi_number, write_midi


def test_note_to_midi_number_converts_notes():
    assert note_to_midi_number("C4") == 60
    assert note_to_midi_number("A4") == 69
    assert note_to_midi_number("REST") is None


def test_encode_variable_length_handles_small_and_large_values():
    assert encode_variable_length(0) == b"\x00"
    assert encode_variable_length(127) == b"\x7f"
    assert encode_variable_length(128) == b"\x81\x00"


def test_write_midi_creates_valid_file(tmp_path):
    output_file = tmp_path / "song.mid"

    write_midi(["C4", "D4", "REST", "E4"], output_file)

    content = output_file.read_bytes()
    assert content.startswith(b"MThd")
    assert b"MTrk" in content
    assert content.endswith(b"\xff\x2f\x00")
