# Semantic Search with Mosaico

The semantic search provider indexes image topics uploaded to Mosaico for semantic search. `mosaicod` *calls it* each time an image topic is uploaded.

1. The hook server receives the event, answers it, and queues the topic if the ontology tag is supported;
2. A job reads the topic from `mosaicod`, selects frames at a fixed rate, and groups them into time windows;
3. Each window becomes one vector, stored with the topic's locator and the window's time range.

The embedder and the vector database are placeholders for now: vectors are all zeros and nothing is stored. Jobs are kept in memory, so a restart loses the ones not finished. 

## Code

In `src/search_provider/`:

| Module | Contents |
|---|---|
| `config.py` | Settings, read from the environment |
| `hook.py` | HTTP server that turns events into jobs |
| `jobs.py` | Queue that runs the jobs |
| `indexer.py` | The indexing job, point ids and payloads |
| `windowing.py` | Frame sampling and time windows |
| `embedder.py` | Embedder interface and placeholder |
| `vectorstore.py` | Vector database interface and placeholder |

## Run with Docker

From this folder:

```bash
cp .env.example .env   # optional, to change the default settings
docker compose up --build
```

This starts the search provider, an empty vector database, and an idle container in place of the embedder. The first build takes a while, as it compiles the SDK.

Then register the hook, with the address at which `mosaicod` reaches the search provider:

```bash
mosaicod hook create http://localhost:8080/
```

If `mosaicod` runs in a container, connect that container to the `semantic-net` network and register `http://search-provider:8080/` instead (or http://host.docker.internal:8080/).

## Run locally

```bash
uv sync
uv run --directory src python -m search_provider
```

## Configuration

The service refuses to start if a value is invalid.

| Variable | Default | Description |
|---|---|---|
| `INDEXED_ONTOLOGY_TAGS` | `Image,CompressedImage` | Ontology tags to index, separated by commas. Only these two are supported. |
| `WINDOW_LENGTH_S` | `5` | Length of a window, in seconds |
| `SAMPLING_FPS` | `5` | Frames kept per second |
| `MAX_CONCURRENT_TOPICS` | `2` | Topics indexed at the same time |
| `HOOK_HOST` | `localhost` | Address the hook server listens on. Compose sets `0.0.0.0`. |
| `HOOK_PORT` | `8080` | Port the hook server listens on |
| `MOSAICOD_HOST` | `localhost` | Host of `mosaicod`. Compose defaults to `host.docker.internal`, the machine running Docker. |
| `MOSAICOD_PORT` | `6726` | Port of `mosaicod` |
| `MOSAICOD_API_KEY` | none | API key with the `read` permission, if `mosaicod` requires one |
| `EMBEDDING_MODEL` | `Qwen3-VL-Embedding-2B` | Model name, also used as the collection name |
| `EMBEDDING_DIM` | `2048` | Length of the vectors |
| `EMBEDDER_ADDRESS` | `localhost:8001` | Address of the embedder. Set by Compose, not used yet. |
| `VECTORDB_URL` | `http://localhost:6333` | Address of the vector database. Set by Compose, not used yet. |

## Tests

```bash
uv run pytest
```
