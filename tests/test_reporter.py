import json

from mdtest.models import Block, Result
from mdtest.reporter import report


def test_json() -> None:
    data = json.loads(report([Result(Block("x.md", 1, "bash", "echo"), "PASS")], "json"))
    assert data["summary"]["pass"] == 1
