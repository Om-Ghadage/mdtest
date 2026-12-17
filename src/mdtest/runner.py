import importlib
import io
import tarfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from typing import Any, Protocol

from mdtest.compare import compare
from mdtest.images import DEFAULT_IMAGES
from mdtest.models import Block, Result


class Backend(Protocol):
    def run(
        self, image: str, filename: str, code: str, timeout: int, memory: str, network: bool
    ) -> tuple[int, str, str]: ...


class DockerBackend:
    def __init__(self) -> None:
        self._sessions: dict[str, tuple[Any, Any]] = {}

    def close(self) -> None:
        for client, container in self._sessions.values():
            try:
                container.remove(force=True)
            finally:
                client.close()
        self._sessions.clear()

    def ping(self) -> None:
        docker: Any = importlib.import_module("docker")

        client = docker.from_env()
        try:
            client.ping()
        finally:
            client.close()

    def run(
        self, image: str, filename: str, code: str, timeout: int, memory: str, network: bool
    ) -> tuple[int, str, str]:
        docker: Any = importlib.import_module("docker")

        client = docker.from_env()
        container = None
        try:
            try:
                client.images.get(image)
            except docker.errors.ImageNotFound:
                from rich import print as rprint

                rprint(f"pulling image {image}")
                client.images.pull(image)
            group = filename.split("_")[1]
            if "_isolated" in filename:
                group = f"isolated-{filename}"
            session_key = f"{image}:{memory}:{network}:{group}"
            if session_key in self._sessions:
                client.close()
                client, container = self._sessions[session_key]
            else:
                container = client.containers.create(
                    image,
                    command=["sleep", "infinity"],
                    working_dir="/work",
                    mem_limit=memory,
                    network_disabled=not network,
                    labels={"mdtest": "1"},
                    user="1000:1000" if "slim" in image else None,
                )
                container.start()
                self._sessions[session_key] = (client, container)
            stream = io.BytesIO()
            with tarfile.open(fileobj=stream, mode="w") as tar:
                payload = code.encode()
                info = tarfile.TarInfo(filename)
                info.size = len(payload)
                tar.addfile(info, io.BytesIO(payload))
            stream.seek(0)
            container.put_archive("/work", stream)
            lang = filename.split("_")[0]
            command = {
                "bash": ["bash", f"/work/{filename}"],
                "python": ["python", f"/work/{filename}"],
                "node": ["node", f"/work/{filename}"],
            }[lang]
            exec_response = client.api.exec_create(container.id, command, workdir="/work")
            exec_id = str(exec_response["Id"])
            output_box: list[Any] = []
            error_box: list[BaseException] = []

            def wait_exec() -> None:
                try:
                    output_box.append(client.api.exec_start(exec_id, demux=True, stream=False))
                except (OSError, RuntimeError, ValueError) as exc:
                    error_box.append(exc)

            worker = threading.Thread(target=wait_exec, daemon=True)
            worker.start()
            worker.join(timeout)
            if worker.is_alive():
                container.kill()
                raise TimeoutError
            if error_box:
                raise RuntimeError(str(error_box[0]))
            output = output_box[0]
            inspect = client.api.exec_inspect(exec_id)
            stdout, stderr = output if output else (b"", b"")
            return (
                int(inspect.get("ExitCode") or 0),
                (stdout or b"").decode(errors="replace"),
                (stderr or b"").decode(errors="replace"),
            )
        finally:
            if container is None:
                client.close()


def run_block(block: Block, backend: Backend, config: dict[str, Any], index: int = 0) -> Result:
    if "skip" in block.tags:
        return Result(block, "SKIP")
    if not block.code.strip():
        return Result(block, "ERROR", message="empty test block")
    if block.lang not in DEFAULT_IMAGES:
        return Result(block, "ERROR", message=f"unknown language: {block.lang}")
    image_map = config.get("images", {})
    image = (
        str(image_map.get(block.lang, DEFAULT_IMAGES[block.lang]))
        if isinstance(image_map, dict)
        else DEFAULT_IMAGES[block.lang]
    )
    started = time.monotonic()
    timeout = int(config.get("timeout", 60))
    if timeout <= 0:
        return Result(block, "FAIL", message="TIMEOUT: timeout must be greater than zero")
    pool = ThreadPoolExecutor(max_workers=1)
    future = pool.submit(
        backend.run,
        image,
        f"{block.lang}_{abs(hash(block.file))}_{index}{'_isolated' if 'isolated' in block.tags else ''}.code",
        block.code,
        timeout,
        str(config.get("memory", "512m")),
        bool(config.get("network", True)),
    )
    try:
        code, stdout, stderr = future.result(timeout=timeout)
    except FutureTimeout:
        future.cancel()
        pool.shutdown(wait=False, cancel_futures=True)
        return Result(
            block,
            "FAIL",
            duration=time.monotonic() - started,
            message="TIMEOUT: container execution exceeded timeout; later blocks will use a fresh container",
        )
    except (OSError, RuntimeError, ValueError, KeyError, TypeError) as exc:
        pool.shutdown(wait=True)
        return Result(block, "ERROR", duration=time.monotonic() - started, message=str(exc))
    pool.shutdown(wait=True)
    passed, diff = code == 0, ""
    if passed and block.expected is not None:
        passed, diff = compare(
            block.expected,
            stdout + stderr if config.get("compare_stderr") else stdout,
            config.get("ignore_patterns", []),
        )
    return Result(
        block,
        "PASS" if passed else "FAIL",
        stdout,
        stderr,
        time.monotonic() - started,
        code,
        "" if passed else "command failed or output differed",
        diff,
    )
