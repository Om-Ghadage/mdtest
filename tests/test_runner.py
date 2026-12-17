from mdtest.models import Block
from mdtest.runner import run_block


class Fake:
    def run(
        self, image: str, filename: str, code: str, timeout: int, memory: str, network: bool
    ) -> tuple[int, str, str]:
        return 0, "ok\n", ""


def test_fake_runner() -> None:
    result = run_block(Block("x.md", 1, "bash", "echo ok", "ok"), Fake(), {})
    assert result.status == "PASS"
