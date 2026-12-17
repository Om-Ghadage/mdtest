from pathlib import Path

from mdtest.parser import parse_markdown


def test_parse_and_output(tmp_path: Path) -> None:
    file = tmp_path / "x.md"
    file.write_text("```py test\nprint(1)\n```\n```output\n1\n```", encoding="utf-8")
    blocks, warnings = parse_markdown(file)
    assert not warnings and blocks[0].lang == "python" and blocks[0].expected == "1"
