# Build from the repository root: the SDK is built from source, with its Rust core.
FROM rust:slim-bookworm AS builder

COPY --from=ghcr.io/astral-sh/uv:0.13.7 /uv /usr/local/bin/uv
ENV UV_PYTHON_INSTALL_DIR=/python UV_LINK_MODE=copy

WORKDIR /mosaico
COPY proto proto
COPY mosaicod mosaicod
COPY sdk sdk
COPY semantic_search/pyproject.toml semantic_search/uv.lock semantic_search/.python-version semantic_search/

WORKDIR /mosaico/semantic_search
RUN uv sync --locked --no-dev --no-editable

FROM debian:bookworm-slim

COPY --from=builder /python /python
COPY --from=builder /mosaico/semantic_search/.venv /mosaico/semantic_search/.venv
COPY semantic_search/src/search_provider /app/search_provider

ENV PATH=/mosaico/semantic_search/.venv/bin:$PATH PYTHONUNBUFFERED=1 HOOK_HOST=0.0.0.0
WORKDIR /app
USER 1000:1000

# The hook server stops cleanly on an interrupt, not on the default SIGTERM
STOPSIGNAL SIGINT
CMD ["python", "-m", "search_provider"]
