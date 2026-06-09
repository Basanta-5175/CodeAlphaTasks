const canvas = document.querySelector("#output-canvas");
const context = canvas.getContext("2d");
const videoSource = document.querySelector("#video-source");
const imageSource = document.querySelector("#image-source");
const cameraButton = document.querySelector("#camera-button");
const fileInput = document.querySelector("#file-input");
const demoButton = document.querySelector("#demo-button");
const stopButton = document.querySelector("#stop-button");
const confidenceInput = document.querySelector("#confidence-threshold");
const confidenceValue = document.querySelector("#confidence-value");
const statusText = document.querySelector("#status-text");
const modelState = document.querySelector("#model-state");
const fpsValue = document.querySelector("#fps-value");
const detectionCount = document.querySelector("#detection-count");
const trackCount = document.querySelector("#track-count");
const objectList = document.querySelector("#object-list");

let model = null;
let tracker = new ObjectTracker();
let animationId = null;
let demoTimerId = null;
let activeStream = null;
let lastFrameTime = performance.now();
let demoFrame = 0;
let runningMode = "";

loadModel();

cameraButton.addEventListener("click", startCamera);
fileInput.addEventListener("change", handleFileUpload);
demoButton.addEventListener("click", startDemo);
stopButton.addEventListener("click", stopProcessing);
confidenceInput.addEventListener("input", updateConfidenceText);
updateConfidenceText();

async function loadModel() {
  try {
    if (!window.cocoSsd) {
      throw new Error("COCO-SSD library was not loaded.");
    }

    model = await cocoSsd.load();
    modelState.textContent = "Ready";
    statusText.textContent = "Model ready. Start camera, upload media, or run the sample demo.";
  } catch (error) {
    modelState.textContent = "Offline demo";
    statusText.textContent = "Model could not load. You can still run the sample tracking demo.";
  }
}

async function startCamera() {
  if (!model) {
    statusText.textContent = "Please wait until the detection model is ready.";
    return;
  }

  stopProcessing();

  try {
    activeStream = await navigator.mediaDevices.getUserMedia({
      video: { width: 960, height: 540 },
      audio: false,
    });
    videoSource.srcObject = activeStream;
    await videoSource.play();

    runningMode = "camera";
    tracker.reset();
    stopButton.disabled = false;
    statusText.textContent = "Camera running. Detecting and tracking objects...";
    processVideoFrame();
  } catch (error) {
    statusText.textContent = "Camera could not start. Check browser permission or use upload/demo mode.";
  }
}

function handleFileUpload(event) {
  const file = event.target.files[0];
  if (!file) {
    return;
  }

  stopProcessing();
  const fileUrl = URL.createObjectURL(file);

  if (file.type.startsWith("image/")) {
    imageSource.onload = async () => {
      runningMode = "image";
      tracker.reset();
      stopButton.disabled = false;
      await processImage();
      URL.revokeObjectURL(fileUrl);
    };
    imageSource.src = fileUrl;
    statusText.textContent = "Image loaded. Running object detection...";
    return;
  }

  if (file.type.startsWith("video/")) {
    videoSource.onloadeddata = async () => {
      runningMode = "video";
      tracker.reset();
      stopButton.disabled = false;
      videoSource.loop = true;
      await videoSource.play();
      statusText.textContent = "Video running. Detecting and tracking objects...";
      processVideoFrame();
    };
    videoSource.srcObject = null;
    videoSource.src = fileUrl;
    return;
  }

  statusText.textContent = "Please upload an image or video file.";
}

async function processImage() {
  if (!model) {
    statusText.textContent = "Detection model is not ready.";
    return;
  }

  setCanvasSize(imageSource.naturalWidth, imageSource.naturalHeight);
  context.drawImage(imageSource, 0, 0, canvas.width, canvas.height);
  const rawDetections = await model.detect(imageSource);
  const scaledDetections = scaleDetections(
    rawDetections,
    imageSource.naturalWidth,
    imageSource.naturalHeight
  );
  const detections = filterDetections(scaledDetections);
  const tracks = tracker.update(detections);
  drawBoxes(tracks);
  updateStats(detections, tracks);
  statusText.textContent = buildDetectionStatus("Image processed.", rawDetections.length, detections.length);
}

async function processVideoFrame() {
  if (!model || !videoSource.videoWidth || !videoSource.videoHeight) {
    animationId = requestAnimationFrame(processVideoFrame);
    return;
  }

  setCanvasSize(videoSource.videoWidth, videoSource.videoHeight);
  context.drawImage(videoSource, 0, 0, canvas.width, canvas.height);

  const rawDetections = await model.detect(videoSource);
  const scaledDetections = scaleDetections(
    rawDetections,
    videoSource.videoWidth,
    videoSource.videoHeight
  );
  const detections = filterDetections(scaledDetections);
  const tracks = tracker.update(detections);
  drawBoxes(tracks);
  updateStats(detections, tracks);

  if (runningMode === "camera" || runningMode === "video") {
    animationId = requestAnimationFrame(processVideoFrame);
  }
}

function startDemo() {
  stopProcessing();
  runningMode = "demo";
  tracker.reset();
  demoFrame = 0;
  stopButton.disabled = false;
  statusText.textContent = "Sample tracking demo running.";
  runDemoFrame();
}

function runDemoFrame() {
  setCanvasSize(960, 540);
  drawDemoBackground();

  const detections = filterDetections(buildDemoDetections(demoFrame));
  const tracks = tracker.update(detections);
  drawBoxes(tracks);
  updateStats(detections, tracks);

  demoFrame += 1;
  if (runningMode === "demo") {
    demoTimerId = setTimeout(() => {
      animationId = requestAnimationFrame(runDemoFrame);
    }, 80);
  }
}

function buildDemoDetections(frame) {
  const xOffset = (frame * 3) % 500;
  const yWave = Math.sin(frame / 20) * 25;

  return [
    {
      class: "person",
      score: 0.91,
      bbox: [80 + xOffset, 150 + yWave, 120, 210],
    },
    {
      class: "car",
      score: 0.86,
      bbox: [660 - xOffset * 0.6, 310, 160, 90],
    },
  ];
}

function drawDemoBackground() {
  context.fillStyle = "#eef4ff";
  context.fillRect(0, 0, canvas.width, canvas.height);

  context.fillStyle = "#dbeafe";
  context.fillRect(0, canvas.height - 130, canvas.width, 130);

  context.fillStyle = "#bfdbfe";
  for (let x = 0; x < canvas.width; x += 80) {
    context.fillRect(x, canvas.height - 95, 42, 6);
  }
}

function drawBoxes(tracks) {
  tracks.forEach((track) => {
    const [x, y, width, height] = track.bbox;
    const label = `${track.class} #${track.id}`;
    const scoreText = `${Math.round(track.score * 100)}%`;

    context.lineWidth = 4;
    context.strokeStyle = "#22c55e";
    context.strokeRect(x, y, width, height);

    context.font = "16px Arial";
    const labelWidth = context.measureText(`${label} ${scoreText}`).width + 18;
    context.fillStyle = "#22c55e";
    context.fillRect(x, Math.max(0, y - 30), labelWidth, 28);

    context.fillStyle = "#0f172a";
    context.fillText(`${label} ${scoreText}`, x + 8, Math.max(18, y - 10));
  });
}

function scaleDetections(detections, sourceWidth, sourceHeight) {
  const scaleX = canvas.width / sourceWidth;
  const scaleY = canvas.height / sourceHeight;

  return detections.map((detection) => {
    const [x, y, width, height] = detection.bbox;
    return {
      ...detection,
      bbox: [x * scaleX, y * scaleY, width * scaleX, height * scaleY],
    };
  });
}

function filterDetections(detections) {
  const threshold = getConfidenceThreshold();
  return detections.filter((detection) => detection.score >= threshold);
}

function getConfidenceThreshold() {
  return Number(confidenceInput.value) || 0.7;
}

function updateConfidenceText() {
  confidenceValue.textContent = `${Math.round(getConfidenceThreshold() * 100)}%`;
}

function buildDetectionStatus(message, rawCount, keptCount) {
  const removedCount = rawCount - keptCount;
  if (removedCount <= 0) {
    return message;
  }

  const word = removedCount === 1 ? "guess" : "guesses";
  return `${message} Ignored ${removedCount} low-confidence ${word}.`;
}

function updateStats(detections, tracks) {
  const now = performance.now();
  const fps = 1000 / Math.max(1, now - lastFrameTime);
  lastFrameTime = now;

  fpsValue.textContent = Math.round(fps);
  detectionCount.textContent = detections.length;
  trackCount.textContent = tracks.length;
  renderObjectList(tracks);
}

function renderObjectList(tracks) {
  objectList.innerHTML = "";

  if (!tracks.length) {
    const emptyItem = document.createElement("li");
    emptyItem.textContent = "No objects yet.";
    objectList.append(emptyItem);
    return;
  }

  tracks.forEach((track) => {
    const item = document.createElement("li");
    item.innerHTML = `<strong>${track.class} #${track.id} </strong><span>Confidence: ${Math.round(
      track.score * 100
    )}%</span>`;
    objectList.append(item);
  });
}

function setCanvasSize(width, height) {
  const maxWidth = 960;
  const ratio = width > maxWidth ? maxWidth / width : 1;
  canvas.width = Math.round(width * ratio);
  canvas.height = Math.round(height * ratio);
}

function stopProcessing() {
  if (animationId) {
    cancelAnimationFrame(animationId);
    animationId = null;
  }

  if (demoTimerId) {
    clearTimeout(demoTimerId);
    demoTimerId = null;
  }

  if (activeStream) {
    activeStream.getTracks().forEach((track) => track.stop());
    activeStream = null;
  }

  videoSource.pause();
  videoSource.removeAttribute("src");
  videoSource.srcObject = null;
  imageSource.removeAttribute("src");
  runningMode = "";
  stopButton.disabled = true;
  tracker.reset();
  clearCanvas();
  updateStats([], []);
  statusText.textContent = "Stopped. Start camera, upload media, or run the sample demo.";
}

function clearCanvas() {
  context.fillStyle = "#eef4ff";
  context.fillRect(0, 0, canvas.width, canvas.height);
}

clearCanvas();
