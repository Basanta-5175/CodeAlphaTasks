import logging
import os
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any

import requests
from bs4 import BeautifulSoup
from deep_translator import GoogleTranslator
from langdetect import DetectorFactory, LangDetectException, detect_langs


logger = logging.getLogger(__name__)
DetectorFactory.seed = 0


LANGUAGES = {
    "auto": "Auto Detect",
    "en": "English",
    "es": "Spanish",
    "fr": "French",
    "de": "German",
    "hi": "Hindi",
    "ne": "Nepali",
    "ja": "Japanese",
    "ko": "Korean",
    "zh": "Chinese (Simplified)",
    "ar": "Arabic",
}

TARGET_LANGUAGES = {code: name for code, name in LANGUAGES.items() if code != "auto"}

MAX_TEXT_LENGTH = 1000
DEFAULT_TIMEOUT_SECONDS = 12
DEFAULT_RETRY_ATTEMPTS = 2
GOOGLE_PROVIDER = "google"
LIBRETRANSLATE_PROVIDER = "libretranslate"
MYMEMORY_PROVIDER = "mymemory"

TRANSLATION_HISTORY: deque[dict[str, Any]] = deque(maxlen=20)


class TranslationError(Exception):
    """Raised when a translation request cannot be completed."""


@dataclass
class ProviderAttempt:
    provider: str
    success: bool
    attempt_number: int
    error: str | None = None


@dataclass
class TranslationResult:
    original_text: str
    translated_text: str
    source_language: str
    target_language: str
    provider: str
    detected_language: str | None = None
    confidence: float | None = None
    attempts: list[ProviderAttempt] = field(default_factory=list)


def validate_translation_request(text: str, source: str, target: str) -> str:
    cleaned_text = (text or "").strip()

    if not cleaned_text:
        raise TranslationError("Please enter text to translate.")

    if len(cleaned_text) > MAX_TEXT_LENGTH:
        raise TranslationError(f"Please keep text under {MAX_TEXT_LENGTH} characters.")

    if source not in LANGUAGES:
        raise TranslationError("Please choose a valid source language.")

    if target not in TARGET_LANGUAGES:
        raise TranslationError("Please choose a valid target language.")

    return cleaned_text


def translate_text(text: str, source: str, target: str) -> TranslationResult:
    cleaned_text = validate_translation_request(text, source, target)
    detected_language, detection_confidence = detect_source_language(cleaned_text, source)

    logger.info(
        "Translation input text=%r source_language_code=%s target_language_code=%s",
        cleaned_text,
        source,
        target,
    )

    if source != "auto" and source == target:
        result = TranslationResult(
            original_text=cleaned_text,
            translated_text=cleaned_text,
            source_language=source,
            target_language=target,
            provider="local-same-language",
            detected_language=detected_language,
            confidence=1.0,
        )
        _record_history(result)
        logger.info("Final translated output=%r", result.translated_text)
        return result

    attempts: list[ProviderAttempt] = []
    errors: list[str] = []

    for provider in _provider_chain():
        for attempt_number in range(1, _retry_attempts() + 1):
            try:
                translated_text, provider_confidence = _translate_with_provider(
                    provider=provider,
                    text=cleaned_text,
                    source=source,
                    target=target,
                    detection_confidence=detection_confidence,
                )
            except Exception as exc:
                error_message = str(exc)
                attempts.append(
                    ProviderAttempt(
                        provider=provider,
                        success=False,
                        attempt_number=attempt_number,
                        error=error_message,
                    )
                )
                errors.append(f"{provider} attempt {attempt_number}: {error_message}")
                logger.warning(
                    "Translation provider failed provider=%s attempt=%s error=%s",
                    provider,
                    attempt_number,
                    error_message,
                )
                if attempt_number < _retry_attempts():
                    time.sleep(0.4 * attempt_number)
                continue

            attempts.append(
                ProviderAttempt(
                    provider=provider,
                    success=True,
                    attempt_number=attempt_number,
                )
            )
            result = TranslationResult(
                original_text=cleaned_text,
                translated_text=translated_text,
                source_language=source if source != "auto" else detected_language or "auto",
                target_language=target,
                provider=provider,
                detected_language=detected_language,
                confidence=provider_confidence,
                attempts=attempts,
            )
            _record_history(result)
            logger.info("Final translated output=%r", result.translated_text)
            return result

    raise TranslationError("All translation providers failed. " + " | ".join(errors))


def detect_source_language(text: str, requested_source: str) -> tuple[str | None, float | None]:
    if requested_source != "auto":
        return requested_source, 1.0

    try:
        detections = detect_langs(text)
    except LangDetectException:
        logger.info("Auto language detection could not determine a source language.")
        return None, None

    if not detections:
        return None, None

    best = detections[0]
    logger.info(
        "Auto language detection detected_language=%s confidence=%.3f",
        best.lang,
        best.prob,
    )
    return best.lang, round(float(best.prob), 3)


def get_translation_history() -> list[dict[str, Any]]:
    return list(TRANSLATION_HISTORY)


def _translate_with_provider(
    provider: str,
    text: str,
    source: str,
    target: str,
    detection_confidence: float | None,
) -> tuple[str, float | None]:
    if provider in {"google", "googletranslator", "deep-translator"}:
        return _translate_with_googletranslator(text, source, target, detection_confidence)

    if provider == LIBRETRANSLATE_PROVIDER:
        return _translate_with_libretranslate(text, source, target)

    if provider == MYMEMORY_PROVIDER:
        return _translate_with_mymemory(text, source, target)

    raise TranslationError(
        "Unsupported TRANSLATION_PROVIDER. Use 'google', 'libretranslate', or 'mymemory'."
    )


def _translate_with_googletranslator(
    text: str,
    source: str,
    target: str,
    detection_confidence: float | None,
) -> tuple[str, float]:
    google_source = _provider_language_code(GOOGLE_PROVIDER, source)
    google_target = _provider_language_code(GOOGLE_PROVIDER, target)
    translator = GoogleTranslator(source=google_source, target=google_target)

    params = {
        "sl": translator.source,
        "tl": translator.target,
        translator.payload_key: text,
    }
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
        )
    }

    logger.info(
        "Raw API request provider=googletranslator method=GET url=%s params=%s",
        translator._base_url,
        params,
    )
    response = requests.get(
        translator._base_url,
        params=params,
        headers=headers,
        timeout=DEFAULT_TIMEOUT_SECONDS,
    )
    logger.info(
        "Raw API response provider=googletranslator status=%s url=%s body_preview=%r",
        response.status_code,
        response.url,
        response.text[:1200],
    )

    if response.status_code == 429:
        raise TranslationError("GoogleTranslator rate limit reached.")

    if response.status_code >= 400:
        raise TranslationError(f"GoogleTranslator request failed with {response.status_code}.")

    soup = BeautifulSoup(response.text, "html.parser")
    element = soup.find(translator._element_tag, translator._element_query)
    if not element:
        element = soup.find(translator._element_tag, translator._alt_element_query)

    response.close()

    if not element:
        raise TranslationError("GoogleTranslator did not return a translation element.")

    translated_text = element.get_text(strip=True)
    if not translated_text:
        raise TranslationError("GoogleTranslator returned an empty translation.")

    confidence = _estimated_google_confidence(source, detection_confidence)
    return translated_text, confidence


def _translate_with_libretranslate(text: str, source: str, target: str) -> tuple[str, float]:
    url = os.getenv("LIBRETRANSLATE_URL", "https://libretranslate.com/translate")
    payload = {
        "q": text,
        "source": _provider_language_code(LIBRETRANSLATE_PROVIDER, source),
        "target": _provider_language_code(LIBRETRANSLATE_PROVIDER, target),
        "format": "text",
    }
    if source == "auto":
        payload["source"] = "auto"

    api_key = os.getenv("LIBRETRANSLATE_API_KEY")
    if api_key:
        payload["api_key"] = api_key

    logger.info(
        "Raw API request provider=libretranslate method=POST url=%s json=%s",
        url,
        {key: value for key, value in payload.items() if key != "api_key"},
    )
    response = requests.post(url, json=payload, timeout=DEFAULT_TIMEOUT_SECONDS)
    logger.info(
        "Raw API response provider=libretranslate status=%s url=%s body_preview=%r",
        response.status_code,
        response.url,
        response.text[:1200],
    )

    try:
        data = response.json()
    except ValueError as exc:
        raise TranslationError("LibreTranslate returned an unreadable response.") from exc

    if response.status_code >= 400:
        raise TranslationError(data.get("error", "LibreTranslate request failed."))

    translated_text = data.get("translatedText")
    if not translated_text:
        raise TranslationError("LibreTranslate did not return translated text.")

    return translated_text, 0.85


def _translate_with_mymemory(text: str, source: str, target: str) -> tuple[str, float | None]:
    url = os.getenv(
        "MYMEMORY_URL",
        "https://api.mymemory.translated.net/get",
    )
    params = {
        "q": text,
        "langpair": (
            f"{_provider_language_code(MYMEMORY_PROVIDER, source)}|"
            f"{_provider_language_code(MYMEMORY_PROVIDER, target)}"
        ),
    }
    if source == "auto":
        raise TranslationError("MyMemory fallback requires an explicit source language.")

    logger.info(
        "Raw API request provider=mymemory method=GET url=%s params=%s",
        url,
        params,
    )
    response = requests.get(url, params=params, timeout=DEFAULT_TIMEOUT_SECONDS)
    logger.info(
        "Raw API response provider=mymemory status=%s url=%s body_preview=%r",
        response.status_code,
        response.url,
        response.text[:1200],
    )

    try:
        payload = response.json()
    except ValueError as exc:
        raise TranslationError("MyMemory returned an unreadable response.") from exc

    if response.status_code != 200 or payload.get("responseStatus") != 200:
        details = payload.get("responseDetails") or "MyMemory request failed."
        raise TranslationError(details)

    translated_text = payload.get("responseData", {}).get("translatedText")
    if not translated_text:
        raise TranslationError("MyMemory did not return translated text.")

    match = payload.get("responseData", {}).get("match")
    try:
        confidence = float(match) if match is not None else None
    except (TypeError, ValueError):
        confidence = None

    return translated_text, confidence


def _provider_chain() -> list[str]:
    primary = os.getenv("TRANSLATION_PROVIDER", GOOGLE_PROVIDER).strip().lower()
    fallback_raw = os.getenv(
        "FALLBACK_TRANSLATION_PROVIDERS",
        LIBRETRANSLATE_PROVIDER,
    )
    providers = [primary]
    providers.extend(
        provider.strip().lower()
        for provider in fallback_raw.split(",")
        if provider.strip()
    )

    deduped: list[str] = []
    for provider in providers:
        if provider not in deduped:
            deduped.append(provider)
    return deduped


def _provider_language_code(provider: str, language: str) -> str:
    if language == "auto":
        return "auto"

    provider_maps = {
        GOOGLE_PROVIDER: {
            "zh": "zh-CN",
        },
        LIBRETRANSLATE_PROVIDER: {
            "zh": "zh",
        },
        MYMEMORY_PROVIDER: {
            "zh": "zh-CN",
        },
    }
    return provider_maps.get(provider, {}).get(language, language)


def _retry_attempts() -> int:
    try:
        return max(1, int(os.getenv("TRANSLATION_RETRIES", DEFAULT_RETRY_ATTEMPTS)))
    except ValueError:
        return DEFAULT_RETRY_ATTEMPTS


def _estimated_google_confidence(source: str, detection_confidence: float | None) -> float:
    if source == "auto" and detection_confidence is not None:
        return round(max(0.7, min(0.95, detection_confidence * 0.95)), 2)
    return 0.95


def _record_history(result: TranslationResult) -> None:
    TRANSLATION_HISTORY.appendleft(
        {
            "original_text": result.original_text,
            "translated_text": result.translated_text,
            "source_language": result.source_language,
            "target_language": result.target_language,
            "detected_language": result.detected_language,
            "provider": result.provider,
            "confidence": result.confidence,
        }
    )
