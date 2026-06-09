const form = document.querySelector("#translation-form");
const textInput = document.querySelector("#text");
const sourceSelect = document.querySelector("#source");
const targetSelect = document.querySelector("#target");
const swapButton = document.querySelector("#swap-languages");
const translateButton = document.querySelector("#translate-button");
const statusMessage = document.querySelector("#status-message");
const metaOutput = document.querySelector("#meta-output");
const output = document.querySelector("#translated-output");
const copyButton = document.querySelector("#copy-button");
const speakButton = document.querySelector("#speak-button");
const charCount = document.querySelector("#char-count");
const historyList = document.querySelector("#history-list");
let lastTranslatedLanguage = "";

function setResult(text) {
  output.textContent = text;
  copyButton.disabled = !text;
  speakButton.disabled = !text;
}

function setStatus(message, type = "neutral") {
  statusMessage.textContent = message;
  statusMessage.dataset.type = type;
}

function setMeta(data) {
  if (!data) {
    metaOutput.textContent = "";
    return;
  }

  const details = [`Provider: ${data.provider}`];
  if (data.confidence !== null && data.confidence !== undefined) {
    details.push(`Confidence: ${Math.round(data.confidence * 100)}%`);
  }
  if (data.detected_language) {
    details.push(`Detected source: ${data.detected_language}`);
  }
  metaOutput.textContent = details.join(" | ");
}

function renderHistory(items) {
  historyList.replaceChildren();

  if (!items.length) {
    const emptyItem = document.createElement("li");
    emptyItem.textContent = "No translations yet.";
    historyList.append(emptyItem);
    return;
  }

  for (const item of items.slice(0, 5)) {
    const row = document.createElement("li");
    const original = document.createElement("span");
    const translated = document.createElement("strong");
    const meta = document.createElement("small");

    original.textContent = item.original_text;
    translated.textContent = item.translated_text;
    meta.textContent = `${item.source_language} -> ${item.target_language} - ${item.provider}`;

    row.append(original, translated, meta);
    historyList.append(row);
  }
}

async function refreshHistory() {
  try {
    const response = await fetch("/history");
    const data = await response.json();
    if (response.ok && data.ok) {
      renderHistory(data.history);
    }
  } catch {
    // History is helpful, but translation should not fail if history cannot load.
  }
}

textInput.addEventListener("input", () => {
  charCount.textContent = `${textInput.value.length} / ${textInput.maxLength}`;
});

swapButton.addEventListener("click", () => {
  const oldSource = sourceSelect.value;
  sourceSelect.value = targetSelect.value;
  targetSelect.value = oldSource === "auto" ? "en" : oldSource;
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  setResult("");
  setMeta(null);
  lastTranslatedLanguage = "";
  setStatus("Translating...");
  translateButton.disabled = true;

  try {
    const response = await fetch("/translate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        text: textInput.value,
        source: sourceSelect.value,
        target: targetSelect.value,
      }),
    });
    const data = await response.json();

    if (!response.ok || !data.ok) {
      throw new Error(data.error || "Translation failed.");
    }

    setResult(data.translated_text);
    lastTranslatedLanguage = data.target_language;
    setMeta(data);
    setStatus("Translation complete.", "success");
    await refreshHistory();
  } catch (error) {
    setStatus(error.message, "error");
  } finally {
    translateButton.disabled = false;
  }
});

copyButton.addEventListener("click", async () => {
  await navigator.clipboard.writeText(output.textContent);
  setStatus("Copied translated text.", "success");
});

speakButton.addEventListener("click", async () => {
  const spokenText = output.textContent.trim();
  const language = lastTranslatedLanguage || targetSelect.value;
  if (!spokenText) {
    setStatus("There is no translated text to speak.", "error");
    return;
  }

  speakButton.disabled = true;
  setStatus("Generating speech audio...");

  try {
    const response = await fetch("/speak", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: spokenText, language }),
    });

    if (!response.ok) {
      const data = await response.json().catch(() => ({}));
      throw new Error(data.error || "Speech audio failed.");
    }

    const audioBlob = await response.blob();
    const audioUrl = URL.createObjectURL(audioBlob);
    const audio = new Audio(audioUrl);
    audio.addEventListener("ended", () => URL.revokeObjectURL(audioUrl), { once: true });
    await audio.play();
    setStatus("Playing speech audio.", "success");
  } catch (error) {
    const fallbackWorked = speakWithBrowser(spokenText, language);
    if (fallbackWorked) {
      setStatus("Playing with browser speech.", "success");
    } else {
      setStatus(error.message, "error");
    }
  } finally {
    speakButton.disabled = false;
  }
});

refreshHistory();

function speakWithBrowser(text, language) {
  if (!("speechSynthesis" in window)) {
    return false;
  }

  const browserLanguageCodes = {
    en: "en-US",
    es: "es-ES",
    fr: "fr-FR",
    de: "de-DE",
    hi: "hi-IN",
    ne: "ne-NP",
    ja: "ja-JP",
    ko: "ko-KR",
    zh: "zh-CN",
    ar: "ar-SA",
  };
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = browserLanguageCodes[language] || language || "en-US";
  window.speechSynthesis.cancel();
  window.speechSynthesis.speak(utterance);
  return true;
}
