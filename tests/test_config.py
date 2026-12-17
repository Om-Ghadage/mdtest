from mdtest.config import load_config


def test_defaults() -> None:
    assert load_config(None)["timeout"] == 60
