import time
from unittest.mock import MagicMock, patch

from mdtest.models import Block
from mdtest.runner import DockerBackend, run_block


class Fake:
    def run(
        self, image: str, filename: str, code: str, timeout: int, memory: str, network: bool
    ) -> tuple[int, str, str]:
        return 0, "ok\n", ""


def test_fake_runner() -> None:
    result = run_block(Block("x.md", 1, "bash", "echo ok", "ok"), Fake(), {})
    assert result.status == "PASS"


def test_failed_exit_and_stderr() -> None:
    class Failed(Fake):
        def run(
            self, image: str, filename: str, code: str, timeout: int, memory: str, network: bool
        ) -> tuple[int, str, str]:
            return 2, "", "bad command"

    result = run_block(Block("x.md", 1, "bash", "bad"), Failed(), {})
    assert result.status == "FAIL" and result.exit_code == 2 and "bad command" in result.stderr


def test_backend_exception_is_reported_as_error() -> None:
    class Broken(Fake):
        def run(
            self, image: str, filename: str, code: str, timeout: int, memory: str, network: bool
        ) -> tuple[int, str, str]:
            raise RuntimeError("backend failure")

    result = run_block(Block("x.md", 1, "bash", "true"), Broken(), {})
    assert result.status == "ERROR" and result.message == "backend failure"


def test_skip_empty_unknown_and_stderr_comparison() -> None:
    fake = Fake()
    assert run_block(Block("x", 1, "bash", "x", tags=("test", "skip")), fake, {}).status == "SKIP"
    assert run_block(Block("x", 1, "bash", "  "), fake, {}).status == "ERROR"
    assert run_block(Block("x", 1, "wat", "x"), fake, {}).status == "ERROR"

    class WithErr(Fake):
        def run(
            self, image: str, filename: str, code: str, timeout: int, memory: str, network: bool
        ) -> tuple[int, str, str]:
            return 0, "out", "err"

    assert (
        run_block(Block("x", 1, "bash", "x", "outerr"), WithErr(), {"compare_stderr": True}).status
        == "PASS"
    )


def test_timeout() -> None:
    class Slow(Fake):
        def run(
            self, image: str, filename: str, code: str, timeout: int, memory: str, network: bool
        ) -> tuple[int, str, str]:
            time.sleep(0.05)
            return 0, "", ""

    result = run_block(Block("x", 1, "bash", "x"), Slow(), {"timeout": 0})
    assert result.status == "FAIL" and "TIMEOUT" in result.message


def test_docker_backend_reuses_session_and_closes() -> None:
    backend = DockerBackend()
    client = MagicMock()
    client.api.exec_start.return_value = (b"ok\n", b"")
    client.api.exec_inspect.return_value = {"ExitCode": 0}
    container = MagicMock()
    client.containers.create.return_value = container
    with patch("docker.from_env", return_value=client):
        backend.run("bash:5", "bash_file_1.code", "echo ok", 2, "512m", True)
        backend.run("bash:5", "bash_file_2.code", "echo ok", 2, "512m", True)
        assert client.containers.create.call_count == 1
        backend.close()
    container.remove.assert_called_once_with(force=True)


def test_docker_backend_separates_file_groups() -> None:
    backend = DockerBackend()
    clients = []

    def make_client():
        client = MagicMock()
        client.api.exec_start.return_value = (b"", b"")
        client.api.exec_inspect.return_value = {"ExitCode": 0}
        clients.append(client)
        return client

    with patch("docker.from_env", side_effect=make_client):
        backend.run("bash:5", "bash_1_1.code", "true", 2, "512m", True)
        backend.run("bash:5", "bash_2_1.code", "true", 2, "512m", True)
        assert len(backend._sessions) == 2
        backend.close()
