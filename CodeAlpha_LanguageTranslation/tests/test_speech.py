from io import BytesIO

import pytest

from src.speech import SpeechError, synthesize_speech


class FakeGTTS:
    def __init__(self, text, lang):
        self.text = text
        self.lang = lang

    def write_to_fp(self, fp):
        fp.write(f"audio:{self.lang}:{self.text}".encode("utf-8"))


def test_synthesize_speech_maps_chinese_to_gtts_code(monkeypatch):
    calls = {}

    class CapturingGTTS(FakeGTTS):
        def __init__(self, text, lang):
            calls["text"] = text
            calls["lang"] = lang
            super().__init__(text, lang)

    monkeypatch.setattr("src.speech.gTTS", CapturingGTTS)

    audio = synthesize_speech("欢迎", "zh")

    assert isinstance(audio, BytesIO)
    assert calls == {"text": "欢迎", "lang": "zh"}
    assert audio.getvalue() == "audio:zh:欢迎".encode("utf-8")


def test_synthesize_speech_rejects_empty_text():
    with pytest.raises(SpeechError, match="no translated text"):
        synthesize_speech("", "en")
