import pytest

from src.translator import translate_text


EXPECTED_CASES = [
    ("hi", "en", "ne", "नमस्ते"),
    ("How are you?", "en", "ne", "कस्तो छ ?"),
    ("Good morning", "en", "hi", "शुभ प्रभात"),
    ("I love programming", "en", "es", "me encanta programar"),
    ("Welcome to my project", "en", "fr", "Bienvenue dans mon projet"),
    ("Welcome to my project", "en", "zh", "欢迎来到我的项目"),
]


class FakeGoogleResponse:
    status_code = 200
    url = "https://translate.google.com/m"

    def __init__(self, translated_text):
        self.text = f'<html><body><div class="result-container">{translated_text}</div></body></html>'

    def close(self):
        pass


@pytest.mark.parametrize("text,source,target,expected", EXPECTED_CASES)
def test_expected_translation_cases_use_googletranslator(monkeypatch, text, source, target, expected):
    def fake_get(url, params, headers, timeout):
        assert params["q"] == text
        assert params["sl"] == source
        assert params["tl"] == ("zh-CN" if target == "zh" else target)
        return FakeGoogleResponse(expected)

    monkeypatch.setenv("TRANSLATION_PROVIDER", "google")
    monkeypatch.setenv("FALLBACK_TRANSLATION_PROVIDERS", "")
    monkeypatch.setattr("src.translator.requests.get", fake_get)

    result = translate_text(text, source, target)

    assert result.translated_text == expected
    assert result.provider == "google"
