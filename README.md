# mdtest

`mdtest` checks fenced code examples in Markdown by running tagged examples in Docker. It helps catch stale README, tutorial, and documentation commands in local development and CI.

## The problem mdtest solves

Documentation examples often stop working after an API, command-line option, dependency, or setup step changes. Because examples usually sit outside the project's automated tests, these breaks can go unnoticed until a reader tries them. That erodes trust in the documentation and makes onboarding harder.

mdtest turns selected Markdown examples into executable checks. Developers mark a fenced block with `test`; mdtest runs it in a language-specific Docker container, optionally checks its output, and returns a failing exit code when an example breaks. Add it to CI to catch stale instructions during code review, before they reach users.

## Requirements

- Python 3.10 or newer
- Docker Engine or Docker Desktop installed and running for `mdtest run`
- Network access for pulling images and for examples that install packages (unless network is disabled)

`mdtest list` only scans Markdown and does not require Docker.

## Install

Install the distribution from PyPI (distribution name `mdtest-cli`; command name `mdtest`):

```bash
python -m pip install mdtest-cli
```

For local development from a checkout:

```bash
python -m pip install -e ".[dev]"
```

Check the installation and Docker daemon:

```bash
mdtest --version
docker ps
```

> Do not use `pip install mdtest`: that is a different PyPI project. The executable installed by `mdtest-cli` is named `mdtest`.

## Quick start

Add `test` to a fenced block’s info string. Add a fenced `output` block immediately after it to assert standard output:

````markdown
```bash test
printf 'hello from Docker\n'
```
```output
hello from Docker
```
````

Run one file or discover Markdown recursively in a directory:

```console
mdtest run README.md
mdtest run docs/
mdtest list README.md
```

A run prints one status per tagged block. A mismatch includes a unified diff. Exit status is `0` for success, `1` for a failed/error block, `2` for usage/config errors, and `3` when Docker is unavailable. `list` prints each discovered block’s file, opening-fence line, language, and tags without executing it.

## Markdown syntax

Supported languages and aliases:

| Canonical language | Aliases | Default image |
| --- | --- | --- |
| `bash` | `sh`, `shell` | `bash:5` |
| `python` | `py`, `python3` | `python:3.12-slim` |
| `node` | `js`, `javascript` | `node:20-slim` |

The info string is the language followed by space-separated tags:

````markdown
```python test
print(2 + 3)
```
```output
5
```
````

- `test` runs the block. Untagged blocks are ignored.
- `skip` reports the tagged block as `SKIP` without running it. Use `python test skip` for an explicit skipped example.
- `isolated` runs a block in a fresh container: `bash test isolated`.
- `output` is a special fence language, not a runnable language. It attaches to the immediately preceding tested block (blank lines are allowed). Orphan output fences produce warnings.
- Empty or unsupported-language test blocks report `ERROR` rather than crashing the scan.

## Execution model and Docker

The Markdown file is read on the host; mdtest sends only each tagged block’s source into Docker. It writes source to a file under `/work` in the container and invokes the language interpreter. It does not mount the repository, pass the Docker socket into the container, or run example code directly on the host.

Blocks for the same Markdown file and language share a long-lived container, so filesystem changes such as created files persist between blocks. Each block starts a separate interpreter process, so process state such as shell exports does not persist. Blocks tagged `isolated` receive their own container. Containers are labeled `mdtest=1` and removed after the run, including timeout cleanup.

Containers have a memory limit and a per-block timeout. If a block times out, its container is killed; later blocks start with a fresh container and therefore lose the earlier group’s filesystem state. Network access is enabled by default to support package installation. Use `--no-network` or `[run].network = false` to disable container networking.

Check running or leaked mdtest containers from another terminal:

```console
docker ps --filter label=mdtest=1
docker ps -a --filter label=mdtest=1
```

## CLI reference

```text
mdtest run [PATHS...] [OPTIONS]
mdtest list [PATHS...]
mdtest init [--force]
mdtest --version
```

`run` options:

- `--config PATH`: use an explicit TOML configuration; otherwise mdtest discovers `mdtest.toml` in the current directory.
- `--no-network`: disable network access inside containers.
- `--timeout SECONDS`: override the configured per-block timeout.
- `--memory TEXT`: override the container memory limit, such as `512m` or `1g`.
- `--format text|json|junit`: choose terminal, JSON, or JUnit XML output.
- `--output FILE`: write the report to a file.
- `--fail-fast`: stop after the first failed or errored block.
- `--no-color`: disable terminal colors. Colors are also disabled when output is piped or `NO_COLOR` is set.

Use `mdtest init` to create a commented configuration template. It refuses to overwrite an existing file unless `--force` is given.

## Configuration

Example `mdtest.toml`:

```toml
[run]
timeout = 60
memory = "512m"
network = true
fail_fast = false
compare_stderr = false
ignore_patterns = ["\\d{4}-\\d{2}-\\d{2}"]

[images]
bash = "bash:5"
python = "python:3.12-slim"
node = "node:20-slim"

[paths]
include = ["docs/**"]
exclude = ["docs/archive/**"]
```

CLI options override configuration, which overrides defaults. Unknown config keys produce warnings; invalid types, malformed TOML, and invalid regular expressions are configuration errors (exit `2`). Include/exclude patterns filter discovered block file paths.

Output comparison normalizes CRLF to LF, trims trailing whitespace on lines and ignores leading/trailing blank lines. Expected text is otherwise literal; `<ANY>` matches any text on the same line. Each regex in `ignore_patterns` is replaced in both actual and expected output before comparison. By default, only stdout is compared; set `compare_stderr = true` to compare stdout followed by stderr.

## GitHub Actions

After publishing this repository and pushing the `v1.1.0` tag, add a workflow to a consuming repository:

```yaml
name: Documentation examples
on: [pull_request]
jobs:
  docs:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: Om-Ghadage/mdtest@v1.1.0
        with:
          path: docs/
```

The composite Action sets up Python, installs `mdtest-cli` from its checked-out Action repository, and runs `mdtest run`. It accepts `path`, optional `config`, and optional `args` inputs.

## Pre-commit

Add the hook to `.pre-commit-config.yaml`:

```yaml
repos:
  - repo: https://github.com/Om-Ghadage/mdtest
    rev: v1.1.0
    hooks:
      - id: mdtest
        args: [README.md]
```

## Troubleshooting

- **`Docker is unavailable` / daemon connection error:** start Docker Desktop or the Docker Engine, then verify `docker ps` works in the same terminal.
- **`mdtest` command is not found:** install `mdtest-cli` in the active Python environment and ensure that environment’s scripts directory is on `PATH`. The command is `mdtest`, not `mdtest-cli`.
- **`pip` or a package manager is missing inside a bash example:** the default Bash image is a minimal Bash environment, not a Python image. Use a Python block with a Python image for Python/package-install examples, or configure a suitable image.
- **`no test blocks found`:** ensure the path exists and the opening fence info string contains the `test` tag (for example, ` ```bash test `).
- **A file or module is missing in a later block:** check that both blocks use the same language/file group and that the earlier block created the dependency in the container filesystem.

## Security and limitations

mdtest executes arbitrary documentation code inside Docker. Containers have no host mounts, privileged mode, or Docker socket. Docker is an isolation boundary, not a guarantee against every container escape; run only trusted documentation and keep Docker updated. Networking is on by default unless disabled. The current implementation supports Bash, Python, and Node; persistent filesystem state is shared, but process state is not. Startup and package installation can require network access.

## Development and tests

```bash
python -m pip install -e ".[dev]"
ruff check .
ruff format --check .
mypy src
pytest --cov=mdtest --cov-fail-under=85
pytest -m docker -v
mdtest run README.md
```

Docker integration tests skip automatically when the daemon is unavailable. CI runs lint, formatting, strict typing, coverage, and README dogfooding on Python 3.10, 3.11, and 3.12.
