"""
Turns the TopicUploaded events mosaicod sends into indexing jobs (embed + index).
"""

from collections.abc import Callable, Collection

from mosaicolabs.hook import Event, HookServer, TopicUploaded

from .indexer import Topic


def create_hook(
    indexed_tags: Collection[str], enqueue: Callable[[Topic], object]
) -> HookServer:
    """
    Creates the HTTP server that receives the events of mosaicod.

    It answers each request before handling its event. Only an uploaded topic whose
    ontology tag is in `indexed_tags` is passed to `enqueue`.
    """
    hook = HookServer()

    @hook
    def on_event(event: Event) -> None:
        if isinstance(event, TopicUploaded) and event.ontology_tag in indexed_tags:
            enqueue(
                Topic(event.sequence_name, event.topic_name, event.created_timestamp)
            )

    return hook
