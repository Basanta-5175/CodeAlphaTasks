from flask import Flask, jsonify, render_template


app = Flask(__name__)


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/model-info")
def model_info():
    return jsonify(
        {
            "ok": True,
            "task": "Object Detection and Tracking",
            "detector": "TensorFlow.js COCO-SSD pretrained model",
            "tracker": "Simple IoU tracker with persistent IDs",
        }
    )


if __name__ == "__main__":
    app.run(debug=True)
