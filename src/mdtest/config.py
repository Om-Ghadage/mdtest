import re
import warnings
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib
from mdtest.errors import MdtestError

DEFAULTS: dict[str, object] = {
    "timeout": 60,
    "memory": "512m",
    "network": True,
    "fail_fast": False,
    "compare_stderr": False,
    "ignore_patterns": [],
    "include": [],
    "exclude": [],
}


def load_config(path: Path | None) -> dict[str, object]:
    data: dict[str, object] = {}
    if path is None:
        candidate = Path("mdtest.toml")
        path = candidate if candidate.exists() else None
    if path is not None:
        try:
            with path.open("rb") as stream:
                data = tomllib.load(stream)
        except (OSError, ValueError) as exc:
            raise MdtestError(f"cannot read config {path}: {exc}") from exc
    for section in data:
        if section not in {"run", "images", "paths"}:
            warnings.warn(f"unknown config section {section}", stacklevel=2)
    result = dict(DEFAULTS)
    run = data.get("run", {})
    images = data.get("images", {})
    paths = data.get("paths", {})
    if not isinstance(run, dict) or not isinstance(images, dict) or not isinstance(paths, dict):
        raise MdtestError("config [run], [images], and [paths] must be tables")
    valid = set(DEFAULTS)
    for key, value in run.items():
        if key not in valid:
            warnings.warn(f"unknown config key run.{key}", stacklevel=2)
        elif (
            key in {"timeout"}
            and (not isinstance(value, int) or value <= 0)
            or key == "memory"
            and (not isinstance(value, str) or not value.strip())
            or key == "ignore_patterns"
            and (not isinstance(value, list) or not all(isinstance(x, str) for x in value))
            or key in {"network", "fail_fast", "compare_stderr"}
            and not isinstance(value, bool)
        ):
            raise MdtestError(f"invalid config key run.{key}")
        result[key] = value
    for key, value in paths.items():
        if key not in {"include", "exclude"}:
            warnings.warn(f"unknown config key paths.{key}", stacklevel=2)
        elif not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            raise MdtestError(f"invalid config key paths.{key}")
        else:
            result[key] = value
    for key, value in images.items():
        if key not in {"bash", "python", "node"}:
            warnings.warn(f"unknown config key images.{key}", stacklevel=2)
        elif not isinstance(value, str) or not value.strip():
            raise MdtestError(f"invalid config key images.{key}")
    patterns = result["ignore_patterns"]
    for pattern in patterns if isinstance(patterns, list) else []:
        try:
            re.compile(pattern)
        except re.error as exc:
            raise MdtestError(f"invalid config key run.ignore_patterns: {exc}") from exc
    result["images"] = images
    return result
