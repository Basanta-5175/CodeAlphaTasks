const musicForm = document.querySelector("#music-form");
const seedNoteInput = document.querySelector("#seed-note");
const lengthInput = document.querySelector("#length");
const temperatureInput = document.querySelector("#temperature");
const temperatureValue = document.querySelector("#temperature-value");
const generateButton = document.querySelector("#generate-button");
const playButton = document.querySelector("#play-button");
const downloadLink = document.querySelector("#download-link");
const statusText = document.querySelector("#status-text");
const notesOutput = document.querySelector("#notes-output");

let latestNotes = [];

temperatureInput.addEventListener("input", () => {
  temperatureValue.textContent = temperatureInput.value;
});

musicForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  generateButton.disabled = true;
  generateButton.textContent = "Generating...";
  statusText.textContent = "Training pattern selected. Generating new melody...";
  notesOutput.innerHTML = "";
  playButton.disabled = true;
  downloadLink.classList.add("disabled");

  try {
    const response = await fetch("/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        seed_note: seedNoteInput.value,
        length: lengthInput.value,
        temperature: temperatureInput.value,
      }),
    });
    const data = await response.json();

    if (!response.ok || !data.ok) {
      throw new Error(data.error || "Music generation failed.");
    }

    latestNotes = data.notes;
    renderNotes(latestNotes);
    statusText.textContent = `${data.model_type} generated ${latestNotes.length} notes.`;
    playButton.disabled = false;
    downloadLink.href = data.midi_url;
    downloadLink.classList.remove("disabled");
  } catch (error) {
    statusText.textContent = error.message;
  } finally {
    generateButton.disabled = false;
    generateButton.textContent = "Generate Music";
  }
});

playButton.addEventListener("click", async () => {
  if (!latestNotes.length) {
    return;
  }

  playButton.disabled = true;
  playButton.textContent = "Playing...";
  await playMelody(latestNotes);
  playButton.textContent = "Play Preview";
  playButton.disabled = false;
});

function renderNotes(notes) {
  notesOutput.innerHTML = "";

  notes.forEach((note) => {
    const item = document.createElement("span");
    item.textContent = note;
    item.className = note === "REST" ? "note rest-note" : "note";
    notesOutput.append(item);
  });
}

async function playMelody(notes) {
  const audioContext = new AudioContext();
  const noteDuration = 0.28;
  let currentTime = audioContext.currentTime + 0.05;

  notes.forEach((note) => {
    if (note === "REST") {
      currentTime += noteDuration;
      return;
    }

    const frequency = noteToFrequency(note);
    if (!frequency) {
      currentTime += noteDuration;
      return;
    }

    const oscillator = audioContext.createOscillator();
    const gain = audioContext.createGain();

    oscillator.type = "sine";
    oscillator.frequency.value = frequency;
    gain.gain.setValueAtTime(0.0001, currentTime);
    gain.gain.exponentialRampToValueAtTime(0.22, currentTime + 0.02);
    gain.gain.exponentialRampToValueAtTime(0.0001, currentTime + noteDuration - 0.03);

    oscillator.connect(gain);
    gain.connect(audioContext.destination);
    oscillator.start(currentTime);
    oscillator.stop(currentTime + noteDuration);
    currentTime += noteDuration;
  });

  const totalTime = Math.max(0, currentTime - audioContext.currentTime);
  await new Promise((resolve) => setTimeout(resolve, totalTime * 1000));
  await audioContext.close();
}

function noteToFrequency(note) {
  const semitones = {
    C: 0,
    "C#": 1,
    DB: 1,
    D: 2,
    "D#": 3,
    EB: 3,
    E: 4,
    F: 5,
    "F#": 6,
    GB: 6,
    G: 7,
    "G#": 8,
    AB: 8,
    A: 9,
    "A#": 10,
    BB: 10,
    B: 11,
  };

  const match = note.match(/^([A-G](?:#|B)?)([0-8])$/);
  if (!match) {
    return null;
  }

  const noteName = match[1];
  const octave = Number(match[2]);
  const midiNumber = 12 * (octave + 1) + semitones[noteName];
  return 440 * 2 ** ((midiNumber - 69) / 12);
}
