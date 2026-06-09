from pathlib import Path

from flask import Flask, jsonify, render_template, request

from services.faq_bot import FAQBot, FAQBotError


app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent
FAQ_FILE = BASE_DIR / "data" / "faqs.csv"
faq_bot = FAQBot(FAQ_FILE)


@app.get("/")
def index():
    return render_template("index.html", faqs=faq_bot.faqs)


@app.post("/ask")
def ask():
    data = request.get_json(silent=True) or request.form
    question = data.get("question", "")

    try:
        result = faq_bot.answer_question(question)
    except FAQBotError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400
    except Exception:
        return jsonify({"ok": False, "error": "Unexpected chatbot error."}), 500

    return jsonify(
        {
            "ok": True,
            "question": result.user_question,
            "answer": result.answer,
            "matched_question": result.matched_question,
            "confidence": result.confidence,
            "is_fallback": result.is_fallback,
        }
    )


if __name__ == "__main__":
    app.run(debug=True)
