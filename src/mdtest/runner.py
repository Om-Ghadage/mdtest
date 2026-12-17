import io
import tarfile
import threading
import time
from typing import Any, Protocol

from mdtest.compare import compare
from mdtest.images import DEFAULT_IMAGES
from mdtest.models import Block, Result


class Backend(Protocol):
    def run(
        self, image: str, filename: str, code: str, timeout: int, memory: str, network: bool
    ) -> tuple[int, str, str]: ...


class DockerBackend:
    def ping(self) -> None:
        import docker  # type: ignore[import-untyped]

        client = docker.from_env()
        try:
            client.ping()
        finally:
            client.close()

    def run(
        self, image: str, filename: str, code: str, timeout: int, memory: str, network: bool
    ) -> tuple[int, str, str]:
        import docker  # type: ignore[import-untyped]

        client = docker.from_env()
        try:
            try:
                client.images.get(image)
            except docker.errors.ImageNotFound:
                from rich import print as rprint

                rprint(f"pulling image {image}")
                client.images.pull(image)
            container = client.containers.create(
                image,
                command=["sleep", "infinity"],
                working_dir="/work",
                mem_limit=memory,
                network_disabled=not network,
                labels={"mdtest": "1"},
                user="1000:1000" if "slim" in image else None,
            )
            try:
                container.start()
                stream = io.BytesIO()
                with tarfile.open(fileobj=stream, mode="w") as tar:
                    payload = code.encode()
                    info = tarfile.TarInfo(filename)
                    info.size = len(payload)
                    info.mode = 0o644
                    tar.addfile(info, io.BytesIO(payload))
                stream.seek(0)
                container.put_archive("/work", stream)
                lang = filename.split("_")[0]
                command = {
                    "bash": ["bash", f"/work/{filename}"],
                    "python": ["python", f"/work/{filename}"],
                    "node": ["node", f"/work/{filename}"],
                }[lang]
                exec_id = client.api.exec_create(container.id, command, workdir="/work")
                output = client.api.exec_start(exec_id, demux=True, stream=False)
                inspect = client.api.exec_inspect(exec_id)
                stdout, stderr = output if output else (b"", b"")
                return (
                    int(inspect.get("ExitCode") or 0),
                    (stdout or b"").decode(errors="replace"),
                    (stderr or b"").decode(errors="replace"),
                )
            finally:
                container.remove(force=True)
        finally:
            client.close()


def run_block(block: Block, backend: Backend, config: dict[str, Any], index: int = 0) -> Result:
    if "skip" in block.tags:
        return Result(block, "SKIP")
    if not block.code.strip():
        return Result(block, "ERROR", message="empty test block")
    if block.lang not in DEFAULT_IMAGES:
        return Result(block, "ERROR", message=f"unknown language: {block.lang}")
    image = str((config.get("images") or {}).get(block.lang, DEFAULT_IMAGES[block.lang]))
    start = time.monotonic()
    outcome: list[tuple[int, str, str]] = []
    error: list[BaseException] = []
    worker = threading.Thread(
        target=lambda: _capture(backend, image, block, config, index, outcome, error), daemon=True
    )
    worker.start()
    worker.join(int(config.get("timeout", 60)))
    if worker.is_alive():
        return Result(
            block,
            "FAIL",
            duration=time.monotonic() - start,
            message="TIMEOUT: container execution exceeded timeout",
        )
    if error:
        return Result(block, "ERROR", duration=time.monotonic() - start, message=str(error[0]))
    code, stdout, stderr = outcome[0]
    passed = code == 0
    diff = ""
    if passed and block.expected is not None:
        actual = stdout + stderr if config.get("compare_stderr") else stdout
        passed, diff = compare(block.expected, actual, config.get("ignore_patterns", []))
    return Result(
        block,
        "PASS" if passed else "FAIL",
        stdout,
        stderr,
        time.monotonic() - start,
        code,
        "" if passed else "command failed or output differed",
        diff,
    )


def _capture(
    backend: Backend,
    image: str,
    block: Block,
    config: dict[str, Any],
    index: int,
    outcome: list[tuple[int, str, str]],
    error: list[BaseException],
) -> None:
    try:
        outcome.append(
            backend.run(
                image,
                f"{block.lang}_{index}.code",
                block.code,
                int(config.get("timeout", 60)),
                str(config.get("memory", "512m")),
                bool(config.get("network", True)),
            )
        )
    except (OSError, RuntimeError, ValueError, KeyError, TypeError) as exc:
        error.append(exc)
