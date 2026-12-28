"""
Indexing jobs queue module.
If the application restarts, it loses the jobs not finished.
"""

import logging
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

from .indexer import Topic

logger = logging.getLogger(__name__)


class JobQueue:
    """Runs `index` on each topic, on at most `max_workers` topics at once."""

    def __init__(self, index: Callable[[Topic], int], max_workers: int) -> None:
        self._index = index
        self._pool = ThreadPoolExecutor(max_workers, thread_name_prefix="index")
        self._active: set[str] = set()
        self._lock = threading.Lock()

    def enqueue(self, topic: Topic) -> bool:
        """
        Queues a topic and returns without waiting for its job to finish.

        Returns:
            `False` if the topic already has a job queued or running, and is skipped.
        """
        with self._lock:
            if topic.locator in self._active:
                logger.info("%s is already queued: skipped", topic.locator)
                return False
            self._pool.submit(self._run, topic)
            self._active.add(topic.locator)

        logger.info("%s queued", topic.locator)
        return True

    def close(self) -> None:
        """Drops the jobs not started yet and waits for the running ones."""
        self._pool.shutdown(wait=True, cancel_futures=True)

    def _run(self, topic: Topic) -> None:
        try:
            count = self._index(topic)
            logger.info("%s done: %d windows", topic.locator, count)
        except Exception:
            logger.exception("%s failed", topic.locator)
        finally:
            with self._lock:
                self._active.discard(topic.locator)
