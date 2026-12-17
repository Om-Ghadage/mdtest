import json
from xml.etree import ElementTree

from mdtest.models import Block, Result
from mdtest.reporter import report


def test_json() -> None:
    data = json.loads(report([Result(Block("x.md", 1, "bash", "echo"), "PASS")], "json"))
    assert data["summary"]["pass"] == 1


def test_junit_xml_and_text(tmp_path) -> None:
    items = [Result(Block("x.md", 2, "bash", "x"), "FAIL", stderr="oops", message="bad")]
    xml = report(items, "junit")
    assert ElementTree.fromstring(xml).find(".//failure") is not None
    text = report(items, "text", str(tmp_path / "report.txt"), color=False)
    assert "FAIL" in text and "bad" in (tmp_path / "report.txt").read_text(encoding="utf-8")


def test_json_report_file(tmp_path) -> None:
    path = tmp_path / "out.json"
    report([Result(Block("a.md", 1, "python", "x"), "SKIP")], "json", str(path))
    assert json.loads(path.read_text(encoding="utf-8"))["summary"]["skip"] == 1
