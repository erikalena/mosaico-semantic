import io
from uuid import NAMESPACE_URL, uuid5

import pytest
from mosaicolabs import CompressedImage, Image, ImageFormat
from PIL import Image as PILImage

from search_provider.config import Config
from search_provider.indexer import Topic, build_payload, encode_image, point_id
from search_provider.windowing import Frame, Window


def test_point_ids_never_change():
    # Points already stored are found again only through the same ids.
    assert point_id("episode_042/camera", 0) == uuid5(
        NAMESPACE_URL, '["episode_042/camera", 0]'
    )
    assert point_id("episode_042/camera", 1) != point_id("episode_042/camera", 0)


def test_payload():
    topic = Topic("episode_042", "/camera", 7)
    window = Window(2, 100, 200, [Frame(110, b""), Frame(120, b"")])
    config = Config(sampling_fps=2, window_length_s=10)

    assert build_payload(topic, window, config) == {
        "locator": "episode_042/camera",
        "topic_created_ns": 7,
        "ordinal": 2,
        "num_frames": 2,
        "fps": config.sampling_fps,
        "window_s": config.window_length_s,
        "start_ns": 100,
        "end_ns": 200,
        "model_id": config.embedding_model,
    }


def test_a_jpeg_is_passed_on_unchanged():
    image = CompressedImage(data=b"\xff\xd8jpeg", format=ImageFormat.JPEG)
    assert encode_image(image) == b"\xff\xd8jpeg"


def test_a_raw_image_becomes_a_png():
    picture = PILImage.new("RGB", (4, 2), (255, 0, 0))

    decoded = PILImage.open(io.BytesIO(encode_image(Image.from_pillow(picture))))

    assert decoded.format == "PNG"
    assert decoded.size == (4, 2)
    assert decoded.getpixel((0, 0)) == (255, 0, 0)


def test_video_frames_are_refused():
    with pytest.raises(ValueError, match="h264"):
        encode_image(CompressedImage(data=b"\x00", format=ImageFormat.H264))
