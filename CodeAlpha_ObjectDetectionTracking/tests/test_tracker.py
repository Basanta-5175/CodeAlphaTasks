from services.tracker import Detection, SimpleTracker, calculate_iou


def test_calculate_iou_returns_overlap_score():
    first_box = [10, 10, 100, 100]
    second_box = [60, 60, 100, 100]

    score = calculate_iou(first_box, second_box)

    assert round(score, 2) == 0.14


def test_tracker_keeps_same_id_for_overlapping_object():
    tracker = SimpleTracker(iou_threshold=0.2)

    first_tracks = tracker.update([Detection("person", 0.9, [10, 10, 100, 180])])
    second_tracks = tracker.update([Detection("person", 0.88, [20, 15, 100, 180])])

    assert first_tracks[0].track_id == second_tracks[0].track_id
    assert second_tracks[0].label == "person"


def test_tracker_creates_new_id_for_different_object():
    tracker = SimpleTracker(iou_threshold=0.2)

    tracker.update([Detection("person", 0.9, [10, 10, 100, 180])])
    tracks = tracker.update([Detection("car", 0.8, [15, 15, 100, 180])])

    assert len(tracks) == 2
    assert {track.label for track in tracks} == {"person", "car"}


def test_tracker_removes_lost_tracks():
    tracker = SimpleTracker(max_missed_frames=1)

    tracker.update([Detection("person", 0.9, [10, 10, 100, 180])])
    tracker.update([])
    tracks = tracker.update([])

    assert tracks == []
