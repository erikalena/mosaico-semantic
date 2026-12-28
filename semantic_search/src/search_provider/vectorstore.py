"""
Vector database interface module.
This module defines the interface for the vector database used in the semantic search system.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Protocol
from uuid import UUID


@dataclass(frozen=True)
class Point:
    id: UUID
    vector: list[float]
    payload: dict[str, Any]


class VectorStore(Protocol):
    def upsert(self, collection: str, points: Sequence[Point]) -> None:
        """Stores `points`, replacing the ones having the same ids."""
        ...


class BlankVectorStore:
    """Stands in for the VectorDB adapter: it discards every point."""

    def upsert(self, collection: str, points: Sequence[Point]) -> None:
        pass
