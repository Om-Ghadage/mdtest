# mdtest

Run fenced code examples in Markdown inside Docker containers so documentation regressions fail CI.

## Install

```bash
pip install mdtest-cli
```

Docker must be running. mdtest runs snippets only in containers and never executes them on the host.

## Quickstart

Tag a fenced code block with `test`; add an `output` fence immediately after it to check stdout:

```bash test
printf 'hello\n'
```
```output
hello
```

Run `mdtest run README.md`. Run `mdtest list docs/` to inspect discovered blocks.

## Tags

`test` runs the block. `skip` reports it as skipped. `isolated` requests a fresh container for that block. Blocks normally share a container with other blocks from the same Markdown file and language.

## Config

`mdtest.toml` supports `[run]` keys `timeout`, `memory`, `network`, `fail_fast`, `compare_stderr`, and `ignore_patterns`; `[images]` overrides for bash, python and node; and `[paths]` include/exclude globs.

## CI and hooks

Use `uses: YOUR_GITHUB_OWNER/mdtest@v1` with `path: docs/` in GitHub Actions after publishing this repository and creating a version tag. For local development, install the pre-commit hook declared in `.pre-commit-hooks.yaml`.

## Exit codes

0 means success or no blocks, 1 means a block failed, 2 means usage/configuration error, and 3 means Docker unavailable.

## Security model

Examples execute inside Docker, without host mounts, privileged mode, or Docker socket. Network access is on by default and can be disabled with `--no-network`. Treat Docker as the isolation boundary and only run trusted documentation.

## Limitations

Docker must be installed and running. Snippets share filesystem state in a file/language group, but shell process state (such as exported environment variables) does not persist between blocks. Docker image startup and package installation require network access unless disabled. Container execution is a safety boundary, not a guarantee against all container escape vulnerabilities; run only trusted documentation.
