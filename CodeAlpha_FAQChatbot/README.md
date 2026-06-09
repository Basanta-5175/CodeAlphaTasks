# CodeAlpha FAQ Chatbot

Task 2 from the CodeAlpha Artificial Intelligence internship.

## What This Project Does

This project is a simple FAQ chatbot for the CodeAlpha AI Internship. The user asks a question, and the app returns the most similar FAQ answer from a small dataset.

It is a retrieval-based chatbot, not a generative chatbot. That means it does not invent answers. It chooses the closest matching question from the FAQ dataset.

## How The Flow Works

1. The user opens the Flask web app.
2. The user types a question in the chat box.
3. JavaScript sends the question to the Flask `/ask` route.
4. Python cleans the question text.
5. The chatbot converts the user question and FAQ questions into TF-IDF vectors.
6. Cosine similarity compares the user question with all FAQ questions.
7. The best matching answer is returned if confidence is high enough.
8. If confidence is low, the chatbot returns a fallback message.
9. The frontend displays the answer in the chat area.

## Tech Stack

- Python
- Flask
- HTML, CSS, JavaScript
- Pure Python TF-IDF vectorization
- Cosine similarity
- Pytest

## Project Structure

```text
CodeAlpha_FAQChatbot/
  app.py
  requirements.txt
  README.md
  data/
    faqs.csv
  services/
    faq_bot.py
  static/
    css/
      style.css
    js/
      app.js
  templates/
    index.html
  tests/
    test_app.py
    test_faq_bot.py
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

## Run Tests

```powershell
pytest
```

## Example Questions

- What is the CodeAlpha AI Internship?
- What is Task 2?
- How do I submit my project?
- What technologies are used in this chatbot?
- What should I show in the demo video?
- What happens if the chatbot is not confident?

## Demo Checklist

For your CodeAlpha submission video, show:

- Activating the virtual environment
- Installing dependencies
- Running `python app.py`
- Asking a question that matches an FAQ
- Asking an unrelated question to show the fallback message
- Showing the GitHub repository

## Limitations

- The chatbot can answer only from the FAQ dataset.
- If the dataset is small, some questions may not match well.
- This project uses a small pure-Python TF-IDF implementation, so it is lightweight but less semantic than transformer embeddings.
