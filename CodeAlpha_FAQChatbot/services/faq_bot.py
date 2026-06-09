import csv
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path


MIN_CONFIDENCE = 0.25


class FAQBotError(Exception):
    """Raised when the FAQ bot cannot answer a request."""


@dataclass
class FAQItem:
    question: str
    answer: str


@dataclass
class FAQAnswer:
    user_question: str
    answer: str
    matched_question: str | None
    confidence: float
    is_fallback: bool


class FAQBot:
    def __init__(self, faq_file: Path, min_confidence: float = MIN_CONFIDENCE):
        self.faq_file = faq_file
        self.min_confidence = min_confidence
        self.faqs = load_faqs(faq_file)
        self.question_tokens = [tokenize(item.question) for item in self.faqs]
        self.idf_scores = calculate_idf(self.question_tokens)
        self.question_vectors = [
            build_tfidf_vector(tokens, self.idf_scores)
            for tokens in self.question_tokens
        ]

    def answer_question(self, question: str) -> FAQAnswer:
        cleaned_question = clean_text(question)
        if not cleaned_question:
            raise FAQBotError("Please enter a question.")

        user_tokens = tokenize(question)
        user_vector = build_tfidf_vector(user_tokens, self.idf_scores)
        scores = [
            cosine_similarity(user_vector, faq_vector)
            for faq_vector in self.question_vectors
        ]
        best_index = max(range(len(scores)), key=scores.__getitem__)
        best_score = round(scores[best_index], 3)
        best_match = self.faqs[best_index]

        if best_score < self.min_confidence:
            return FAQAnswer(
                user_question=question.strip(),
                answer="I am not sure about that. Please ask a question related to the internship or project FAQ.",
                matched_question=None,
                confidence=best_score,
                is_fallback=True,
            )

        return FAQAnswer(
            user_question=question.strip(),
            answer=best_match.answer,
            matched_question=best_match.question,
            confidence=best_score,
            is_fallback=False,
        )


def clean_text(text: str) -> str:
    text = (text or "").lower().strip()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def tokenize(text: str) -> list[str]:
    cleaned_text = clean_text(text)
    return [word for word in cleaned_text.split() if word not in STOP_WORDS]


def calculate_idf(documents: list[list[str]]) -> dict[str, float]:
    total_documents = len(documents)
    all_words = sorted({word for document in documents for word in document})
    idf_scores = {}

    for word in all_words:
        documents_with_word = sum(1 for document in documents if word in document)
        idf_scores[word] = math.log((1 + total_documents) / (1 + documents_with_word)) + 1

    return idf_scores


def build_tfidf_vector(tokens: list[str], idf_scores: dict[str, float]) -> dict[str, float]:
    if not tokens:
        return {}

    word_counts = Counter(tokens)
    total_words = len(tokens)
    vector = {}

    for word, count in word_counts.items():
        if word not in idf_scores:
            continue
        term_frequency = count / total_words
        vector[word] = term_frequency * idf_scores[word]

    return vector


def cosine_similarity(first_vector: dict[str, float], second_vector: dict[str, float]) -> float:
    if not first_vector or not second_vector:
        return 0.0

    common_words = set(first_vector) & set(second_vector)
    dot_product = sum(first_vector[word] * second_vector[word] for word in common_words)
    first_length = math.sqrt(sum(value * value for value in first_vector.values()))
    second_length = math.sqrt(sum(value * value for value in second_vector.values()))

    if first_length == 0 or second_length == 0:
        return 0.0

    return dot_product / (first_length * second_length)


def load_faqs(faq_file: Path) -> list[FAQItem]:
    if not faq_file.exists():
        raise FAQBotError(f"FAQ file not found: {faq_file}")

    faqs: list[FAQItem] = []
    with faq_file.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            question = (row.get("question") or "").strip()
            answer = (row.get("answer") or "").strip()
            if question and answer:
                faqs.append(FAQItem(question=question, answer=answer))

    if not faqs:
        raise FAQBotError("No FAQs found in the dataset.")

    return faqs


STOP_WORDS = {
    "a",
    "an",
    "and",
    "are",
    "can",
    "do",
    "does",
    "for",
    "how",
    "i",
    "is",
    "my",
    "of",
    "or",
    "the",
    "to",
    "what",
}
