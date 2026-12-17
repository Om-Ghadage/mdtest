from pathlib import Path

from markdown_it import MarkdownIt

from mdtest.images import ALIASES
from mdtest.models import Block


def parse_markdown(path: Path) -> tuple[list[Block], list[str]]:
    text = path.read_text(encoding="utf-8-sig")
    tokens = MarkdownIt().parse(text)
    blocks: list[Block] = []
    warnings: list[str] = []
    pending: Block | None = None
    for token in tokens:
        if token.type != "fence":
            continue
        info = (token.info or "").split()
        language = info[0].lower() if info else ""
        tags = tuple(info[1:])
        line = (token.map[0] + 1) if token.map else 1
        if language == "output":
            if pending is not None:
                pending.expected = token.content.rstrip("\n")
                pending = None
            else:
                warnings.append(f"{path}:{line}: orphan output block")
            continue
        if "test" not in tags:
            pending = None
            continue
        block = Block(str(path), line, ALIASES.get(language, language), token.content, tags=tags)
        blocks.append(block)
        pending = block
    return blocks, warnings
