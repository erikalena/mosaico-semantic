"""
Embedding model interface.

This module defines the interface for embedding models used in the semantic search system.
"""

from collections.abc import Sequence
from typing import Protocol


class Embedder(Protocol):
    def embed_video(self, frames: Sequence[bytes]) -> list[float]:
        """Returns one vector for a clip of encoded images, given in time order."""
        ...


class BlankEmbedder:
    """Stands in for the embedder adapter: every vector it returns is all zeros."""

    def __init__(self, dimension: int) -> None:
        self._dimension = dimension

    def embed_video(self, frames: Sequence[bytes]) -> list[float]:
        return [0.0] * self._dimension
