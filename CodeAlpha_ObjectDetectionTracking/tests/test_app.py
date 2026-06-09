from app import app


def test_home_page_loads():
    with app.test_client() as client:
        response = client.get("/")

    assert response.status_code == 200
    assert b"Object Detection and Tracking" in response.data
    assert b"Start Camera" in response.data


def test_model_info_route():
    with app.test_client() as client:
        response = client.get("/model-info")

    data = response.get_json()

    assert response.status_code == 200
    assert data["ok"] is True
    assert "COCO-SSD" in data["detector"]
    assert "tracker" in data
