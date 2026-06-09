import pytest

from src.translator import (
    TranslationError,
    translate_text,
    validate_translation_request,
)


class FakeGoogleResponse:
    status_code = 200
    url = "https://translate.google.com/m?sl=en&tl=ne&q=hi"

    def __init__(self, translated_text="नमस्ते"):
        self.text = f'<html><body><div class="result-container">{translated_text}</div></body></html>'

    def close(self):
        pass


class FakeMyMemoryResponse:
    status_code = 200
    url = "https://api.mymemory.translated.net/get?q=Hello&langpair=en%7Ces"
    text = '{"responseData":{"translatedText":"Hola","match":0.91},"responseStatus":200}'

    @staticmethod
    def json():
        return {
            "responseStatus": 200,
            "responseData": {"translatedText": "Hola", "match": 0.91},
        }


def test_validate_translation_request_rejects_empty_text():
    with pytest.raises(TranslationError, match="Please enter text"):
        validate_translation_request("   ", "en", "es")


def test_validate_translation_request_rejects_auto_target():
    with pytest.raises(TranslationError, match="valid target"):
        validate_translation_request("Hello", "en", "auto")


def test_same_language_returns_original_text(monkeypatch):
    monkeypatch.setenv("TRANSLATION_PROVIDER", "google")

    result = translate_text("Hello", "en", "en")

    assert result.translated_text == "Hello"
    assert result.provider == "local-same-language"
    assert result.confidence == 1.0


def test_googletranslator_provider_parses_nepali_response(monkeypatch):
    def fake_get(url, params, headers, timeout):
        assert url == "https://translate.google.com/m"
        assert params == {"sl": "en", "tl": "ne", "q": "hi"}
        assert timeout == 12
        return FakeGoogleResponse("नमस्ते")

    monkeypatch.setenv("TRANSLATION_PROVIDER", "google")
    monkeypatch.setenv("FALLBACK_TRANSLATION_PROVIDERS", "")
    monkeypatch.setattr("src.translator.requests.get", fake_get)

    result = translate_text("hi", "en", "ne")

    assert result.translated_text == "नमस्ते"
    assert result.provider == "google"
    assert result.confidence == 0.95


def test_googletranslator_maps_chinese_code_to_supported_code(monkeypatch):
    def fake_get(url, params, headers, timeout):
        assert params == {"sl": "en", "tl": "zh-CN", "q": "Welcome"}
        return FakeGoogleResponse("欢迎")

    monkeypatch.setenv("TRANSLATION_PROVIDER", "google")
    monkeypatch.setenv("FALLBACK_TRANSLATION_PROVIDERS", "")
    monkeypatch.setattr("src.translator.requests.get", fake_get)

    result = translate_text("Welcome", "en", "zh")

    assert result.translated_text == "欢迎"
    assert result.target_language == "zh"


def test_mymemory_provider_still_parses_response_when_explicitly_used(monkeypatch):
    def fake_get(url, params, timeout):
        assert params["q"] == "Hello"
        assert params["langpair"] == "en|es"
        return FakeMyMemoryResponse()

    monkeypatch.setenv("TRANSLATION_PROVIDER", "mymemory")
    monkeypatch.setenv("FALLBACK_TRANSLATION_PROVIDERS", "")
    monkeypatch.setattr("src.translator.requests.get", fake_get)

    result = translate_text("Hello", "en", "es")

    assert result.translated_text == "Hola"
    assert result.provider == "mymemory"
    assert result.confidence == 0.91


def test_invalid_provider_is_reported(monkeypatch):
    monkeypatch.setenv("TRANSLATION_PROVIDER", "unknown")
    monkeypatch.setenv("FALLBACK_TRANSLATION_PROVIDERS", "")

    with pytest.raises(TranslationError, match="Unsupported"):
        translate_text("Hello", "en", "es")
