import logging
from io import BytesIO

from gtts import gTTS
from gtts.lang import tts_langs


logger = logging.getLogger(__name__)

MAX_SPEECH_LENGTH = 1000

TTS_LANGUAGE_CODES = {
    "en": "en",
    "es": "es",
    "fr": "fr",
    "de": "de",
    "hi": "hi",
    "ne": "ne",
    "ja": "ja",
    "ko": "ko",
    "zh": "zh",
    "ar": "ar",
}


class SpeechError(Exception):
    """Raised when text-to-speech audio cannot be generated."""


def synthesize_speech(text: str, language: str) -> BytesIO:
    cleaned_text = (text or "").strip()
    if not cleaned_text:
        raise SpeechError("There is no translated text to speak.")

    if len(cleaned_text) > MAX_SPEECH_LENGTH:
        raise SpeechError(f"Please keep speech text under {MAX_SPEECH_LENGTH} characters.")

    tts_language = TTS_LANGUAGE_CODES.get(language)
    if not tts_language:
        raise SpeechError("Text-to-speech does not support this language yet.")

    supported_languages = tts_langs()
    if tts_language not in supported_languages:
        raise SpeechError(f"gTTS does not support language code {tts_language}.")

    logger.info(
        "Raw TTS request provider=gtts language=%s text=%r",
        tts_language,
        cleaned_text,
    )
    audio = BytesIO()
    try:
        gTTS(text=cleaned_text, lang=tts_language).write_to_fp(audio)
    except Exception as exc:
        logger.exception("TTS provider failed provider=gtts language=%s", tts_language)
        raise SpeechError(f"Could not generate speech audio: {exc}") from exc

    audio.seek(0)
    logger.info("Raw TTS response provider=gtts bytes=%s", len(audio.getvalue()))
    return audio
