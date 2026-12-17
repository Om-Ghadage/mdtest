from pathlib import Path

from mdtest.discovery import discover


def test_discover_markdown(tmp_path: Path) -> None:
    (tmp_path / "a.md").write_text("", encoding="utf-8")
    assert len(discover((tmp_path,))) == 1
