"""Selects frames at a fixed rate and groups them into time windows."""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from typing import Protocol


class Timestamped(Protocol):
    @property
    def timestamp_ns(self) -> int: ...


@dataclass(frozen=True)
class Frame:
    timestamp_ns: int
    data: bytes
    """The image, encoded as JPEG or PNG."""


@dataclass(frozen=True)
class Window:
    """The frames with `start_ns <= timestamp_ns < end_ns`."""

    ordinal: int
    start_ns: int
    end_ns: int
    frames: list[Frame]


def sample[T: Timestamped](items: Iterable[T], fps: float) -> Iterator[T]:
    """
    Yields the first item of each interval of `1 / fps` seconds.

    `items` must be in time order. The intervals start at the first item.
    """
    period_ns = round(1e9 / fps)
    first_ns = last_slot = None

    for item in items:
        if first_ns is None:
            first_ns = item.timestamp_ns
        slot = (item.timestamp_ns - first_ns) // period_ns
        if slot != last_slot:
            last_slot = slot
            yield item


def split_windows(frames: Iterable[Frame], window_s: float) -> Iterator[Window]:
    """
    Groups `frames` into consecutive windows of `window_s` seconds.

    `frames` must be in time order. The first window starts at the first frame. A
    window without frames is skipped, and its ordinal is not reused.
    """
    window_ns = round(window_s * 1e9)
    first_ns = window = None

    for frame in frames:
        if first_ns is None:
            first_ns = frame.timestamp_ns
        ordinal = (frame.timestamp_ns - first_ns) // window_ns

        if window is None or ordinal != window.ordinal:
            if window is not None:
                yield window
            start_ns = first_ns + ordinal * window_ns
            window = Window(ordinal, start_ns, start_ns + window_ns, [])
        window.frames.append(frame)

    if window is not None:
        yield window
