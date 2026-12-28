import logging
import sys

from pydantic import ValidationError

from .config import load_config
from .embedder import BlankEmbedder
from .hook import create_hook
from .indexer import Indexer
from .jobs import JobQueue
from .vectorstore import BlankVectorStore

logger = logging.getLogger("search_provider")


def main() -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )

    try:
        config = load_config()
    except ValidationError as e:
        sys.exit(f"invalid configuration: {e}")

    logger.info("config: %s", config)
    logger.warning(
        "The embedder and the vector database are placeholders at the moment. No actual data is being stored."
    )

    indexer = Indexer(config, BlankEmbedder(config.embedding_dim), BlankVectorStore())
    jobs = JobQueue(indexer.index, config.max_concurrent_topics)
    hook = create_hook(config.indexed_ontology_tags, jobs.enqueue)

    try:
        hook.start(config.hook_host, config.hook_port)
    finally:
        jobs.close()


if __name__ == "__main__":
    main()
