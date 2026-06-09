from pathlib import Path

import pytest

from services.faq_bot import FAQBot, FAQBotError, clean_text, load_faqs


FAQ_FILE = Path(__file__).resolve().parents[1] / "data" / "faqs.csv"


def test_clean_text_removes_punctuation_and_lowercases():
    assert clean_text("How do I SUBMIT my project?") == "how do i submit my project"


def test_load_faqs_reads_dataset():
    faqs = load_faqs(FAQ_FILE)

    assert len(faqs) >= 10
    assert faqs[0].question
    assert faqs[0].answer


def test_bot_returns_best_matching_answer():
    bot = FAQBot(FAQ_FILE)

    result = bot.answer_question("How can I submit the task?")

    assert not result.is_fallback
    assert "GitHub" in result.answer
    assert result.confidence > 0


def test_bot_returns_fallback_for_unrelated_question():
    bot = FAQBot(FAQ_FILE)

    result = bot.answer_question("What is the weather on Mars?")

    assert result.is_fallback
    assert result.matched_question is None


def test_bot_rejects_empty_question():
    bot = FAQBot(FAQ_FILE)

    with pytest.raises(FAQBotError, match="Please enter"):
        bot.answer_question("   ")
