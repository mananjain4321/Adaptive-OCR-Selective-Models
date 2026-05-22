from app.websocket.stream_manager import OCRStreamManager


def test_stream_manager_sequence_and_filter():
    manager = OCRStreamManager()
    manager.emit("job-1", "page_started", {"page": 1})
    manager.emit("job-1", "page_complete", {"page": 1})
    manager.emit("job-2", "page_started", {"page": 1})

    events = manager.get_events_since("job-1", 0)
    assert len(events) == 2
    assert events[0]["seq"] == 1
    assert events[1]["seq"] == 2

    new_events = manager.get_events_since("job-1", 1)
    assert len(new_events) == 1
    assert new_events[0]["event"] == "page_complete"
