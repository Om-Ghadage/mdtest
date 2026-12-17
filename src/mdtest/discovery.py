from pathlib import Path

from mdtest.models import Block
from mdtest.parser import parse_markdown

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__"}


def discover(paths: tuple[Path, ...]) -> list[Path]:
    found: set[Path] = set()
    for path in paths or (Path("."),):
        if not path.exists():
            raise FileNotFoundError(str(path))
        if path.is_file():
            if path.suffix.lower() in {".md", ".markdown"}:
                found.add(path)
            continue
        for item in path.rglob("*"):
            if any(part.startswith(".") or part in SKIP_DIRS for part in item.parts):
                continue
            if item.is_file() and item.suffix.lower() in {".md", ".markdown"}:
                found.add(item)
    return sorted(found, key=lambda p: str(p).lower())


def discover_blocks(paths: tuple[Path, ...]) -> tuple[list[Block], list[str]]:
    blocks: list[Block] = []
    warnings: list[str] = []
    for path in discover(paths):
        found, warns = parse_markdown(path)
        blocks.extend(found)
        warnings.extend(warns)
    return blocks, warnings
