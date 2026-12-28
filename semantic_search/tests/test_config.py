import pytest
from pydantic import ValidationError

from search_provider.config import Config, load_config


def test_defaults():
    assert load_config({}) == Config()


def test_an_empty_variable_takes_the_default():
    assert load_config({"HOOK_PORT": "", "MOSAICOD_API_KEY": ""}) == Config()


def test_values_are_read_from_the_environment():
    settings = load_config(
        {
            "INDEXED_ONTOLOGY_TAGS": " CompressedImage, Image,",
            "WINDOW_LENGTH_S": "2.5",
            "SAMPLING_FPS": "10",
            "MAX_CONCURRENT_TOPICS": "4",
            "UNRELATED": "ignored",
        }
    )

    assert settings.indexed_ontology_tags == {"Image", "CompressedImage"}
    assert settings.window_length_s == 2.5
    assert settings.sampling_fps == 10
    assert settings.max_concurrent_topics == 4


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("HOOK_PORT", "http"),
        ("HOOK_PORT", "70000"),
        ("INDEXED_ONTOLOGY_TAGS", "IMU"),
        ("INDEXED_ONTOLOGY_TAGS", ","),
        ("WINDOW_LENGTH_S", "0"),
        ("SAMPLING_FPS", "-1"),
        ("SAMPLING_FPS", "nan"),
        ("MAX_CONCURRENT_TOPICS", "0"),
        ("EMBEDDING_DIM", "0"),
    ],
)
def test_an_invalid_value_is_rejected(name, value):
    with pytest.raises(ValidationError, match=name.lower()):
        load_config({name: value})


def test_the_api_key_is_not_printed():
    assert "secret" not in str(load_config({"MOSAICOD_API_KEY": "secret"}))
