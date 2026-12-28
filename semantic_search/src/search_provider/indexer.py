"""
Indexing job provider.
The indexing job: from the frames of a topic to points in the vector database.
"""

import io
import json
import uuid
from collections.abc import Iterator
from dataclasses import dataclass

from mosaicolabs import CompressedImage, Image, ImageFormat, MosaicoClient

from .config import Config
from .embedder import Embedder
from .vectorstore import Point, VectorStore
from .windowing import Frame, Window, sample, split_windows


@dataclass(frozen=True)
class Topic:
    sequence_name: str
    topic_name: str
    created_ns: int

    @property
    def locator(self) -> str:
        return f"{self.sequence_name}/{self.topic_name.strip('/')}"


class Indexer:
    def __init__(
        self, settings: Config, embedder: Embedder, store: VectorStore
    ) -> None:
        self._settings = settings
        self._embedder = embedder
        self._store = store

    def index(self, topic: Topic) -> int:
        """
        Reads a topic from mosaicod, then embeds and stores each of its windows.

        Returns:
            The number of windows (vectors) indexed.

        Raises:
            ValueError: If a frame can't be turned into a JPEG or PNG image.
            mosaicolabs.MosaicoError: If mosaicod can't be reached or read.
        """
        count = 0
        windows = split_windows(
            self._read_frames(topic), self._settings.window_length_s
        )
        for window in windows:
            vector = self._embedder.embed_video([f.data for f in window.frames])
            point = Point(
                id=point_id(topic.locator, window.ordinal),
                vector=vector,
                payload=build_payload(topic, window, self._settings),
            )
            self._store.upsert(self._settings.embedding_model, [point])
            count += 1

        return count

    def _read_frames(self, topic: Topic) -> Iterator[Frame]:
        """
        Yields the frames of a topic, sampled at the configured rate.
        """
        s = self._settings
        api_key = s.mosaicod_api_key.get_secret_value() if s.mosaicod_api_key else None

        with MosaicoClient.connect(
            s.mosaicod_host, s.mosaicod_port, api_key=api_key
        ) as client:
            handler = client.topic_handler(topic.sequence_name, topic.topic_name)
            with handler.get_data_streamer() as messages:
                # for each message, sample at the configured fps and yield Frame objects
                for message in sample(messages, s.sampling_fps):
                    yield Frame(message.timestamp_ns, encode_image(message.get_data()))


def encode_image(image: object) -> bytes:
    """
    Returns `image` as JPEG or PNG bytes.

    Raises:
        ValueError: If `image` isn't an image, can't be decoded, or is a frame of an
            H.264 or H.265 video, which can't be decoded on its own.
    """
    match image:
        case CompressedImage(
            format=ImageFormat.JPEG | ImageFormat.JPG | ImageFormat.PNG
        ):
            return bytes(image.data)
        case CompressedImage(format=ImageFormat.H264 | ImageFormat.HEVC):
            raise ValueError(f"{image.format.value} topics are not supported")
        case CompressedImage():
            # other compressed formats are decoded to a PIL image, then re-encoded as PNG
            picture = image.to_image()
        case Image():
            picture = image.to_pillow()
        case _:
            raise ValueError(f"not an image: {type(image).__name__}")

    if picture is None:
        raise ValueError("the image can't be decoded")
    if picture.mode not in ("RGB", "RGBA", "L"):
        raise ValueError(f"unsupported image mode: {picture.mode}")

    # Pillow only encodes to a file, so the PNG is written to one in memory
    buffer = io.BytesIO()
    picture.save(buffer, format="PNG")
    return buffer.getvalue()


def point_id(locator: str, ordinal: int) -> uuid.UUID:
    """
    Returns the id of a window, uuid5 is deterministic and
    always the same for the same topic and ordinal.
    """
    return uuid.uuid5(uuid.NAMESPACE_URL, json.dumps([locator, ordinal]))


def build_payload(topic: Topic, window: Window, settings: Config) -> dict:
    """Returns the metadata stored next to the vector of a window."""
    return {
        "locator": topic.locator,
        "topic_created_ns": topic.created_ns,
        "ordinal": window.ordinal,
        "num_frames": len(window.frames),
        "fps": settings.sampling_fps,
        "window_s": settings.window_length_s,
        "start_ns": window.start_ns,
        "end_ns": window.end_ns,
        "model_id": settings.embedding_model,
    }
