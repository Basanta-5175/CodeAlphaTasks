const chatForm = document.querySelector("#chat-form");
const questionInput = document.querySelector("#question");
const askButton = document.querySelector("#ask-button");
const messages = document.querySelector("#messages");

function addMessage(text, type, metaText = "") {
  const message = document.createElement("div");
  message.className = `message ${type}-message`;
  message.textContent = text;

  if (metaText) {
    const meta = document.createElement("small");
    meta.textContent = metaText;
    message.append(meta);
  }

  messages.append(message);
  messages.scrollTop = messages.scrollHeight;
}

chatForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  const question = questionInput.value.trim();
  if (!question) {
    addMessage("Please type a question first.", "bot");
    return;
  }

  addMessage(question, "user");
  questionInput.value = "";
  askButton.disabled = true;
  askButton.textContent = "Thinking...";

  try {
    const response = await fetch("/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    const data = await response.json();

    if (!response.ok || !data.ok) {
      throw new Error(data.error || "The chatbot could not answer.");
    }

    const confidence = Math.round(data.confidence * 100);
    const metaText = data.is_fallback
      ? `Confidence: ${confidence}%`
      : `Matched: ${data.matched_question} | Confidence: ${confidence}%`;

    addMessage(data.answer, "bot", metaText);
  } catch (error) {
    addMessage(error.message, "bot");
  } finally {
    askButton.disabled = false;
    askButton.textContent = "Ask";
    questionInput.focus();
  }
});
