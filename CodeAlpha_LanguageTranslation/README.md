# CodeAlpha Language Translation Tool

Task 1 from the CodeAlpha Artificial Intelligence internship.

## What This Project Does

This web app lets a user enter text, choose a source language, choose a target language, send the text to a translation API, and display the translated text on screen.

It also includes two optional usability features from the task guide:

- Copy translated text
- Speak translated text using server-generated MP3 audio from `gTTS`

## How The Flow Works

1. The user opens the Flask web app in a browser.
2. The frontend shows a text area, source language dropdown, target language dropdown, and Translate button.
3. When the user clicks Translate, JavaScript sends the text and language choices to the Flask `/translate` route.
4. Flask validates the input.
5. The backend sends the request to GoogleTranslator from `deep-translator`.
6. The API returns translated text.
7. Flask sends translated text, provider, confidence, detected language, and attempt metadata back to the browser as JSON.
8. The frontend displays the result, updates in-memory translation history, and enables Copy and Speak buttons.
9. When Speak is clicked, Flask generates MP3 audio with `gTTS`; browser speech is used only as a fallback.

## Tech Stack

- Python
- Flask
- HTML, CSS, JavaScript
- Requests
- GoogleTranslator from `deep-translator` by default
- Optional LibreTranslate configuration
- MyMemory only as an explicit legacy/debug provider
- gTTS for text-to-speech MP3 audio
- Pytest

## Project Structure

```text
CodeAlpha_LanguageTranslation/
  app.py
  requirements.txt
  README.md
  src/
    __init__.py
    translator.py
  static/
    app.js
    styles.css
  templates/
    index.html
  tests/
    test_translator.py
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

## API Provider

The default provider is GoogleTranslator through `deep-translator`:

```powershell
$env:TRANSLATION_PROVIDER = "google"
```

LibreTranslate is configured as the default fallback provider:

```powershell
$env:FALLBACK_TRANSLATION_PROVIDERS = "libretranslate"
```

MyMemory is not recommended for Nepali because it can return poor public translation-memory matches for short phrases. You can still test it explicitly:

```powershell
$env:TRANSLATION_PROVIDER = "mymemory"
```

To use LibreTranslate as the primary provider:

```powershell
$env:TRANSLATION_PROVIDER = "libretranslate"
$env:LIBRETRANSLATE_URL = "https://libretranslate.com/translate"
$env:LIBRETRANSLATE_API_KEY = "your-api-key-if-required"
```

Useful debugging settings:

```powershell
$env:TRANSLATION_RETRIES = "2"
$env:FALLBACK_TRANSLATION_PROVIDERS = "libretranslate,mymemory"
```

The app logs input text, source language code, target language code, raw provider request, raw provider response preview, and final translated output in the Flask terminal.

## Run Tests

```powershell
pytest
```

## Database

This project does not use a real database yet. Translation history is stored in an in-memory Python `deque`, so it resets whenever the Flask server restarts. For a production version, use SQLite for local persistence or PostgreSQL/MySQL for deployment.

## Demo Checklist

For your CodeAlpha submission video, show:

- Activating the virtual environment
- Installing requirements
- Running `python app.py`
- Opening the web app
- Translating a short sentence, for example English to Spanish
- Using the Copy button
- Using the Speak button
- Showing your GitHub repository

## Known Limitations

- Public free translation APIs can have rate limits.
- Exact translated wording may vary depending on the API provider.
- Browser text-to-speech support depends on the user's browser and system voices.
