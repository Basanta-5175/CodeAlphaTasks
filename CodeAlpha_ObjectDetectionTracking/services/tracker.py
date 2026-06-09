from dataclasses import dataclass


@dataclass
class Detection:
    label: str
    score: float
    box: list[float]


@dataclass
class Track:
    track_id: int
    label: str
    score: float
    box: list[float]
    missed_frames: int = 0


class SimpleTracker:
    """Small IoU tracker used to explain the tracking step."""

    def __init__(self, iou_threshold: float = 0.25, max_missed_frames: int = 4):
        self.iou_threshold = iou_threshold
        self.max_missed_frames = max_missed_frames
        self.next_id = 1
        self.tracks: list[Track] = []

    def update(self, detections: list[Detection]) -> list[Track]:
        matched_detection_indexes = set()

        for track in self.tracks:
            best_index = -1
            best_score = 0.0

            for index, detection in enumerate(detections):
                if index in matched_detection_indexes or detection.label != track.label:
                    continue

                score = calculate_iou(track.box, detection.box)
                if score > best_score:
                    best_score = score
                    best_index = index

            if best_index >= 0 and best_score >= self.iou_threshold:
                detection = detections[best_index]
                track.box = detection.box
                track.score = detection.score
                track.missed_frames = 0
                matched_detection_indexes.add(best_index)
            else:
                track.missed_frames += 1

        for index, detection in enumerate(detections):
            if index in matched_detection_indexes:
                continue

            self.tracks.append(
                Track(
                    track_id=self.next_id,
                    label=detection.label,
                    score=detection.score,
                    box=detection.box,
                )
            )
            self.next_id += 1

        self.tracks = [
            track
            for track in self.tracks
            if track.missed_frames <= self.max_missed_frames
        ]
        return self.tracks[:]


def calculate_iou(first_box: list[float], second_box: list[float]) -> float:
    first_x, first_y, first_width, first_height = first_box
    second_x, second_y, second_width, second_height = second_box

    first_right = first_x + first_width
    first_bottom = first_y + first_height
    second_right = second_x + second_width
    second_bottom = second_y + second_height

    overlap_x = max(0.0, min(first_right, second_right) - max(first_x, second_x))
    overlap_y = max(0.0, min(first_bottom, second_bottom) - max(first_y, second_y))
    overlap_area = overlap_x * overlap_y

    first_area = first_width * first_height
    second_area = second_width * second_height
    union_area = first_area + second_area - overlap_area

    if union_area <= 0:
        return 0.0

    return overlap_area / union_area
