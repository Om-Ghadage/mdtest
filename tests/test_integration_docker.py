import docker
import pytest

from mdtest.models import Block
from mdtest.runner import DockerBackend, run_block


def docker_available() -> bool:
    try:
        client = docker.from_env()
        client.ping()
        client.close()
        return True
    except (docker.errors.DockerException, OSError):
        return False


pytestmark = [
    pytest.mark.docker,
    pytest.mark.skipif(not docker_available(), reason="Docker daemon unavailable"),
]


def test_shared_file_state_and_isolation() -> None:
    backend = DockerBackend()
    config = {"timeout": 15, "memory": "512m", "network": False}
    try:
        first = run_block(
            Block("integration.md", 1, "bash", "echo shared > state.txt"), backend, config, 1
        )
        second = run_block(
            Block("integration.md", 2, "bash", "cat state.txt", "shared\n"), backend, config, 2
        )
        isolated = run_block(
            Block("integration.md", 3, "bash", "test ! -e state.txt", tags=("test", "isolated")),
            backend,
            config,
            3,
        )
        assert first.status == second.status == isolated.status == "PASS"
    finally:
        backend.close()
    client = docker.from_env()
    try:
        assert client.containers.list(all=True, filters={"label": "mdtest=1"}) == []
    finally:
        client.close()


def test_forced_timeout_removes_container() -> None:
    backend = DockerBackend()
    result = run_block(
        Block("timeout.md", 1, "bash", "sleep 10"),
        backend,
        {"timeout": 1, "memory": "512m", "network": False},
        9,
    )
    assert result.status == "FAIL" and "TIMEOUT" in result.message
    backend.close()
    client = docker.from_env()
    try:
        assert client.containers.list(all=True, filters={"label": "mdtest=1"}) == []
    finally:
        client.close()
