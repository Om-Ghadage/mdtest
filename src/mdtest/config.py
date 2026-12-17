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
    result = dict(DEFAULTS)
    run = data.get("run", {})
    images = data.get("images", {})
    if not isinstance(run, dict) or not isinstance(images, dict):
        raise MdtestError("config [run] and [images] must be tables")
    valid = set(DEFAULTS)
    for key, value in run.items():
        if key not in valid:
            warnings.warn(f"unknown config key run.{key}", stacklevel=2)
        elif (
            key in {"timeout"}
            and (not isinstance(value, int) or value <= 0)
            or key == "ignore_patterns"
            and (not isinstance(value, list) or not all(isinstance(x, str) for x in value))
            or key in {"network", "fail_fast", "compare_stderr"}
            and not isinstance(value, bool)
        ):
            raise MdtestError(f"invalid config key run.{key}")
        result[key] = value
    result["images"] = images
    return result
