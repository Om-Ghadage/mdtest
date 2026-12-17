import pytest


@pytest.mark.docker
def test_docker_marker_placeholder() -> None:
    pytest.importorskip("docker")
