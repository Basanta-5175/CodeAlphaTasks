from pathlib import Path

from app import app


def test_home_page_loads():
    with app.test_client() as client:
        response = client.get("/")

    assert response.status_code == 200
    assert b"Music Generation with AI" in response.data


def test_generate_route_returns_notes_and_midi_file():
    with app.test_client() as client:
        response = client.post(
            "/generate",
            json={"seed_note": "C4", "length": 10, "temperature": 0.8},
        )

    data = response.get_json()
    midi_path = Path(app.root_path) / data["midi_url"].lstrip("/")

    assert response.status_code == 200
    assert data["ok"] is True
    assert len(data["notes"]) == 10
    assert data["midi_url"].endswith(".mid")
    assert midi_path.exists()


def test_generate_route_rejects_too_short_length():
    with app.test_client() as client:
        response = client.post("/generate", json={"length": 2})

    data = response.get_json()

    assert response.status_code == 400
    assert data["ok"] is False
