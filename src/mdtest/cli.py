import fnmatch
import os
from pathlib import Path

import click

from mdtest import __version__
from mdtest.config import load_config
from mdtest.discovery import discover_blocks
from mdtest.errors import MdtestError
from mdtest.reporter import report
from mdtest.runner import DockerBackend, run_block


@click.group()
@click.version_option(__version__)
def main() -> None:
    """Test fenced code examples in Markdown."""


@main.command()
@click.argument("paths", nargs=-1, type=click.Path(path_type=Path))
@click.option("--config", type=click.Path(path_type=Path))
@click.option("--no-network", is_flag=True)
@click.option("--timeout", type=click.IntRange(min=1))
@click.option("--memory")
@click.option("--format", "fmt", type=click.Choice(["text", "json", "junit"]), default="text")
@click.option("--output", type=click.Path(path_type=Path))
@click.option("--fail-fast", is_flag=True)
@click.option("--verbose", is_flag=True)
@click.option("--no-color", is_flag=True)
def run(
    paths: tuple[Path, ...],
    config: Path | None,
    no_network: bool,
    timeout: int | None,
    memory: str | None,
    fmt: str,
    output: Path | None,
    fail_fast: bool,
    verbose: bool,
    no_color: bool,
) -> None:
    del verbose
    try:
        settings = load_config(config)
        blocks, warns = discover_blocks(paths or (Path("."),))
        includes = settings.get("include", [])
        excludes = settings.get("exclude", [])
        if isinstance(includes, list) and isinstance(excludes, list) and (includes or excludes):
            blocks = [
                block
                for block in blocks
                if (
                    not includes
                    or any(
                        fnmatch.fnmatch(block.file.replace("\\", "/"), pattern)
                        for pattern in includes
                    )
                )
                and not any(
                    fnmatch.fnmatch(block.file.replace("\\", "/"), pattern) for pattern in excludes
                )
            ]
    except (MdtestError, FileNotFoundError) as exc:
        click.echo(str(exc), err=True)
        raise click.exceptions.Exit(2) from exc
    for warning in warns:
        click.echo(warning, err=True)
    if no_network:
        settings["network"] = False
    if timeout is not None:
        settings["timeout"] = timeout
    if memory:
        settings["memory"] = memory
    if fail_fast:
        settings["fail_fast"] = True
    if not blocks:
        click.echo("no test blocks found")
        return
    backend = DockerBackend()
    results = []
    try:
        backend.ping()
        for index, block in enumerate(blocks):
            results.append(run_block(block, backend, settings, index))
            if settings.get("fail_fast") and results[-1].status in {"FAIL", "ERROR"}:
                break
    except Exception as exc:
        click.echo(f"Docker is unavailable. Start Docker and try again. ({exc})", err=True)
        raise click.exceptions.Exit(3) from exc
    finally:
        backend.close()
    report(
        results, fmt, str(output) if output else None, not no_color and "NO_COLOR" not in os.environ
    )
    if any(r.status in {"FAIL", "ERROR"} for r in results):
        raise click.exceptions.Exit(1)


@main.command(name="list")
@click.argument("paths", nargs=-1, type=click.Path(path_type=Path))
def list_blocks(paths: tuple[Path, ...]) -> None:
    try:
        blocks, warnings = discover_blocks(paths or (Path("."),))
    except FileNotFoundError as exc:
        click.echo(str(exc), err=True)
        raise click.exceptions.Exit(2) from exc
    for b in blocks:
        click.echo(f"{b.file}:{b.line}  {b.lang}  {', '.join(b.tags)}")
    for warning in warnings:
        click.echo(warning, err=True)
    if not blocks:
        click.echo("no test blocks found")


@main.command()
@click.option("--force", is_flag=True)
def init(force: bool) -> None:
    path = Path("mdtest.toml")
    if path.exists() and not force:
        click.echo("mdtest.toml already exists (use --force)", err=True)
        raise click.exceptions.Exit(2)
    path.write_text(
        '# mdtest configuration\n[run]\ntimeout = 60\nmemory = "512m"\nnetwork = true\nfail_fast = false\ncompare_stderr = false\nignore_patterns = []\n\n[images]\nbash = "bash:5"\npython = "python:3.12-slim"\nnode = "node:20-slim"\n\n[paths]\ninclude = []\nexclude = []\n',
        encoding="utf-8",
    )
    click.echo("wrote mdtest.toml")
