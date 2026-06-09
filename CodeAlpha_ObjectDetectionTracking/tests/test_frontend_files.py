from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]


def test_frontend_contains_detection_and_tracking_logic():
    app_js = (BASE_DIR / "static" / "js" / "app.js").read_text(encoding="utf-8")
    tracker_js = (BASE_DIR / "static" / "js" / "tracker.js").read_text(encoding="utf-8")

    assert "model.detect" in app_js
    assert "drawBoxes" in app_js
    assert "filterDetections" in app_js
    assert "confidence-threshold" in app_js
    assert "class ObjectTracker" in tracker_js
    assert "calculateIou" in tracker_js


def test_template_loads_pretrained_model_scripts():
    template = (BASE_DIR / "templates" / "index.html").read_text(encoding="utf-8")

    assert "@tensorflow/tfjs" in template
    assert "@tensorflow-models/coco-ssd" in template
    assert "Min confidence" in template
