from pathlib import Path

import pytest

from mdtest.config import load_config
from mdtest.errors import MdtestError


def test_defaults() -> None:
    assert load_config(None)["timeout"] == 60


def test_invalid_regex_and_image_types(tmp_path: Path) -> None:
    config = tmp_path / "bad.toml"
    config.write_text('[run]\nignore_patterns = ["["]', encoding="utf-8")
    with pytest.raises(MdtestError, match="ignore_patterns"):
        load_config(config)
    config.write_text("[images]\npython = 4", encoding="utf-8")
    with pytest.raises(MdtestError, match="images.python"):
        load_config(config)


def test_paths_config_and_bad_path_types(tmp_path: Path) -> None:
    config = tmp_path / "paths.toml"
    config.write_text(
        '[paths]\ninclude = ["docs/**"]\nexclude = ["docs/private/**"]', encoding="utf-8"
    )
    settings = load_config(config)
    assert settings["include"] == ["docs/**"]
    assert settings["exclude"] == ["docs/private/**"]
    config.write_text('[paths]\ninclude = "docs/**"', encoding="utf-8")
    with pytest.raises(MdtestError, match="paths.include"):
        load_config(config)
