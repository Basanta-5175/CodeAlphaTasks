from app import app


def test_home_page_loads():
    with app.test_client() as client:
        response = client.get("/")

    assert response.status_code == 200
    assert b"FAQ Chatbot" in response.data


def test_ask_route_returns_answer():
    with app.test_client() as client:
        response = client.post(
            "/ask",
            json={"question": "What is Task 2?"},
        )

    data = response.get_json()

    assert response.status_code == 200
    assert data["ok"] is True
    assert "FAQ" in data["answer"]
    assert "confidence" in data


def test_ask_route_rejects_empty_question():
    with app.test_client() as client:
        response = client.post("/ask", json={"question": ""})

    data = response.get_json()

    assert response.status_code == 400
    assert data["ok"] is False
