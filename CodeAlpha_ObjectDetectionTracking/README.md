# CodeAlpha Object Detection and Tracking

Task 4 from the CodeAlpha Artificial Intelligence internship.

## What This Project Does

This project detects objects in a webcam stream, uploaded image, uploaded video, or sample demo. It draws bounding boxes, object labels, confidence scores, and tracking IDs on a canvas in real time.

The detector uses the pretrained COCO-SSD model through TensorFlow.js. The tracker is a simple IoU-based tracker that keeps the same ID when a detected object overlaps with its previous position.

Important limitation: COCO-SSD can only detect the object classes it was trained on. It does not include every real-world object, so items like fans, nail cutters, or normal eyeglasses may be missed or guessed incorrectly. The app uses a minimum confidence filter to reduce weak wrong labels.

## How The Flow Works

1. The Flask app serves the web page.
2. The browser loads TensorFlow.js and the pretrained COCO-SSD model.
3. The user starts the camera, uploads an image/video, or runs the sample demo.
4. Each frame is sent to the detection model.
5. The model returns object labels, confidence scores, and bounding boxes.
6. Low-confidence detections are filtered out.
7. The tracker compares new boxes with previous boxes using IoU.
8. Matching boxes keep the same tracking ID.
9. The app draws the output with labels and IDs on the canvas.

## Tech Stack

- Python
- Flask
- HTML, CSS, JavaScript
- TensorFlow.js
- COCO-SSD pretrained object detection model
- Simple IoU object tracker
- Pytest

## Project Structure

```text
CodeAlpha_ObjectDetectionTracking/
  app.py
  requirements.txt
  README.md
  services/
    tracker.py
  static/
    css/
      style.css
    js/
      app.js
      tracker.js
  templates/
    index.html
  tests/
    test_app.py
    test_frontend_files.py
    test_tracker.py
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

## Demo Checklist

For your CodeAlpha submission video, show:

- Starting the Flask app
- The COCO-SSD model loading
- Running the sample demo
- Starting the webcam or uploading an image/video
- Bounding boxes around detected objects
- Object labels and confidence scores
- Tracking IDs staying with objects across frames
- Changing the minimum confidence slider to reduce weak wrong detections
- Running the test suite

## Task 4 Criteria

- Real-time video input: webcam and uploaded video are supported
- Pretrained object detection model: COCO-SSD through TensorFlow.js
- Frame processing and bounding boxes: done on the canvas
- Object tracking: IoU tracker assigns persistent IDs
- Real-time output with labels and tracking IDs: shown in the UI

## Notes

- The pretrained model loads from a CDN, so internet is needed the first time the page loads.
- Browser camera permission is required for webcam mode.
- The sample demo works even if camera permission is not available.
- This project uses a simple IoU tracker instead of Deep SORT to keep the code understandable for an internship project.
- If you need classes such as fan, nail cutter, or eyeglasses, train a custom model or use a detector trained on those labels.
