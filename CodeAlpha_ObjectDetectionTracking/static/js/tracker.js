class ObjectTracker {
  constructor(iouThreshold = 0.25, maxMissedFrames = 4) {
    this.iouThreshold = iouThreshold;
    this.maxMissedFrames = maxMissedFrames;
    this.nextId = 1;
    this.tracks = [];
  }

  update(detections) {
    const matchedDetections = new Set();

    this.tracks.forEach((track) => {
      let bestIndex = -1;
      let bestScore = 0;

      detections.forEach((detection, index) => {
        if (matchedDetections.has(index) || detection.class !== track.class) {
          return;
        }

        const score = calculateIou(track.bbox, detection.bbox);
        if (score > bestScore) {
          bestScore = score;
          bestIndex = index;
        }
      });

      if (bestIndex >= 0 && bestScore >= this.iouThreshold) {
        const detection = detections[bestIndex];
        track.bbox = detection.bbox;
        track.score = detection.score;
        track.missedFrames = 0;
        matchedDetections.add(bestIndex);
      } else {
        track.missedFrames += 1;
      }
    });

    detections.forEach((detection, index) => {
      if (matchedDetections.has(index)) {
        return;
      }

      this.tracks.push({
        id: this.nextId,
        class: detection.class,
        score: detection.score,
        bbox: detection.bbox,
        missedFrames: 0,
      });
      this.nextId += 1;
    });

    this.tracks = this.tracks.filter(
      (track) => track.missedFrames <= this.maxMissedFrames
    );

    return this.tracks;
  }

  reset() {
    this.nextId = 1;
    this.tracks = [];
  }
}

function calculateIou(firstBox, secondBox) {
  const [firstX, firstY, firstWidth, firstHeight] = firstBox;
  const [secondX, secondY, secondWidth, secondHeight] = secondBox;

  const firstRight = firstX + firstWidth;
  const firstBottom = firstY + firstHeight;
  const secondRight = secondX + secondWidth;
  const secondBottom = secondY + secondHeight;

  const overlapX = Math.max(
    0,
    Math.min(firstRight, secondRight) - Math.max(firstX, secondX)
  );
  const overlapY = Math.max(
    0,
    Math.min(firstBottom, secondBottom) - Math.max(firstY, secondY)
  );
  const overlapArea = overlapX * overlapY;
  const firstArea = firstWidth * firstHeight;
  const secondArea = secondWidth * secondHeight;
  const unionArea = firstArea + secondArea - overlapArea;

  if (unionArea <= 0) {
    return 0;
  }

  return overlapArea / unionArea;
}
