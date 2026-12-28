import http.client
import json
import queue
import socket
import threading
import time

import pytest

from search_provider.hook import create_hook
from search_provider.indexer import Topic

TIMEOUT = 5


def topic_uploaded(topic: str, tag: str) -> dict:
    return {
        "id": "0b6f2c1e-4f1a-4c8e-9a43-2d7e5b1f6a90",
        "type": "topic_uploaded",
        "data": {
            "topic": f"episode_042/{topic}",
            "sequence": "episode_042",
            "session": "episode_042:session",
            "ontology_tag": tag,
            "created_at": 1_000,
        },
    }


SESSION_UPLOADED = {
    "id": "6c1d0a52-93e4-4b7f-8d21-5a0e7c3b9f14",
    "type": "session_uploaded",
    "data": {
        "session": "episode_042:session",
        "sequence": "episode_042",
        "topics": ["episode_042/front_camera"],
        "created_at": 1_000,
    },
}


@pytest.fixture(scope="module")
def server():
    """The hook listening on a free port, as `(port, queued topics)`."""
    queued: queue.Queue[Topic] = queue.Queue()
    hook = create_hook({"Image", "CompressedImage"}, queued.put)

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    threading.Thread(target=hook.start, args=("127.0.0.1", port), daemon=True).start()

    deadline = time.monotonic() + TIMEOUT
    while True:
        try:
            socket.create_connection(("127.0.0.1", port), timeout=TIMEOUT).close()
            break
        except ConnectionRefusedError:
            if time.monotonic() > deadline:
                raise
            time.sleep(0.01)

    return port, queued


def post(port: int, body: bytes) -> int:
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=TIMEOUT)
    try:
        connection.request("POST", "/", body)
        return connection.getresponse().status
    finally:
        connection.close()


@pytest.mark.parametrize("tag", ["Image", "CompressedImage"])
def test_an_image_topic_is_queued(server, tag):
    port, queued = server

    assert post(port, json.dumps(topic_uploaded("front_camera", tag)).encode()) == 200

    topic = queued.get(timeout=TIMEOUT)
    assert topic == Topic("episode_042", "/front_camera", 1_000)
    assert topic.locator == "episode_042/front_camera"


@pytest.mark.parametrize(
    "event",
    [
        topic_uploaded("imu", "IMU"),
        SESSION_UPLOADED,
        {"id": "1", "type": "from_a_newer_mosaicod", "data": {}},
    ],
    ids=["other tag", "session", "unknown type"],
)
def test_any_other_event_is_accepted_and_skipped(server, event):
    port, queued = server

    assert post(port, json.dumps(event).encode()) == 200

    with pytest.raises(queue.Empty):
        queued.get(timeout=0.2)


def test_a_malformed_body_is_rejected(server):
    port, queued = server

    assert post(port, b"not json") == 400
    assert queued.empty()
