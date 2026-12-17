from pathlib import Path

from mdtest.parser import parse_markdown


def test_parse_and_output(tmp_path: Path) -> None:
    file = tmp_path / "x.md"
    file.write_text("```py test\nprint(1)\n```\n```output\n1\n```", encoding="utf-8")
    blocks, warnings = parse_markdown(file)
    assert not warnings and blocks[0].lang == "python" and blocks[0].expected == "1"


def test_fences_aliases_skip_orphan_and_bom(tmp_path: Path) -> None:
    file = tmp_path / "edge.markdown"
    file.write_text(
        "\ufeff~~~py test skip\r\nprint('✓')\r\n~~~\r\n```bash\nnot a test\n```\n```output\nno parent\n```\n",
        encoding="utf-8",
    )
    blocks, warnings = parse_markdown(file)
    assert blocks[0].lang == "python" and "skip" in blocks[0].tags and "✓" in blocks[0].code
    assert warnings and "orphan output" in warnings[0]


def test_unknown_and_empty_blocks_are_kept(tmp_path: Path) -> None:
    file = tmp_path / "empty.md"
    file.write_text("```wat test\n```", encoding="utf-8")
    blocks, _ = parse_markdown(file)
    assert blocks[0].lang == "wat" and blocks[0].code == ""
