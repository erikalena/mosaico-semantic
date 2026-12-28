"""
Settings, read from environment variables.
"""

import os
from collections.abc import Mapping
from typing import Annotated, Literal, get_args

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, SecretStr

ImageTag = Literal["Image", "CompressedImage"]
Port = Annotated[int, Field(ge=1, le=65535)]


def _split_commas(value: object) -> object:
    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]
    return value


class Config(BaseModel):
    """
    Each field is set by the corresponding environment variable.

    The README describes every variable.
    """

    model_config = ConfigDict(frozen=True)

    hook_host: str = "localhost"
    hook_port: Port = 8080

    mosaicod_host: str = "localhost"
    mosaicod_port: Port = 6726
    mosaicod_api_key: SecretStr | None = None

    indexed_ontology_tags: Annotated[
        frozenset[ImageTag], BeforeValidator(_split_commas), Field(min_length=1)
    ] = frozenset(get_args(ImageTag))
    sampling_fps: float = Field(default=5.0, gt=0, le=100, allow_inf_nan=False)
    window_length_s: float = Field(default=5.0, ge=1, le=20, allow_inf_nan=False)
    max_concurrent_topics: int = Field(default=2, ge=1)

    embedder_address: str = "localhost:8001"
    embedding_model: str = "Qwen3-VL-Embedding-2B"
    embedding_dim: int = Field(default=2048, ge=1)

    vectordb_url: str = "http://localhost:6333"


def load_config(env: Mapping[str, str] = os.environ) -> Config:
    """
    Reads the settings from `env`; an unset or empty variable takes its default.

    Raises:
        pydantic.ValidationError: If a value is invalid.
    """
    values = {name: env.get(name.upper()) for name in Config.model_fields}
    return Config.model_validate({k: v for k, v in values.items() if v})
