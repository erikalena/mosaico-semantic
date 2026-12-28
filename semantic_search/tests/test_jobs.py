import queue
import threading

import pytest

from search_provider.indexer import Topic
from search_provider.jobs import JobQueue

TIMEOUT = 5


def topic(name: str) -> Topic:
    return Topic("episode_042", name, 1_000)


@pytest.fixture
def blocked():
    """A queue with one worker, whose jobs report when they start and then wait."""
    started: queue.Queue[Topic] = queue.Queue()
    release = threading.Event()

    def index(topic: Topic) -> int:
        started.put(topic)
        release.wait(TIMEOUT)
        return 1

    jobs = JobQueue(index, max_workers=1)
    yield jobs, started, release
    release.set()
    jobs.close()


def test_a_topic_queued_or_running_is_skipped(blocked):
    jobs, started, release = blocked

    assert jobs.enqueue(topic("/running"))
    started.get(timeout=TIMEOUT)
    assert jobs.enqueue(topic("/waiting"))

    assert not jobs.enqueue(topic("/running"))
    assert not jobs.enqueue(topic("/waiting"))

    release.set()
    assert started.get(timeout=TIMEOUT) == topic("/waiting")


def test_no_more_jobs_than_workers_run_at_once(blocked):
    jobs, started, _ = blocked

    jobs.enqueue(topic("/first"))
    jobs.enqueue(topic("/second"))

    assert started.get(timeout=TIMEOUT) == topic("/first")
    with pytest.raises(queue.Empty):
        started.get(timeout=0.2)


def test_a_failed_job_does_not_stop_the_queue_and_can_be_queued_again():
    attempts: queue.Queue[Topic] = queue.Queue()

    def index(topic: Topic) -> int:
        attempts.put(topic)
        raise RuntimeError("mosaicod is down")

    jobs = JobQueue(index, max_workers=1)
    jobs.enqueue(topic("/camera"))
    jobs.enqueue(topic("/other"))
    attempts.get(timeout=TIMEOUT)
    # With one worker, the second job starts only once the first is over.
    attempts.get(timeout=TIMEOUT)

    assert jobs.enqueue(topic("/camera"))
    assert attempts.get(timeout=TIMEOUT) == topic("/camera")
    jobs.close()
