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

`test` runs the block. `skip` reports it as skipped. `isolated` marks a fresh-container block (currently execution is delegated per block by the MVP runner).

## Config

`mdtest.toml` supports `[run]` keys `timeout`, `memory`, `network`, `fail_fast`, `compare_stderr`, and `ignore_patterns`, and `[images]` overrides for bash, python and node.

## CI and hooks

Use `uses: yourname/mdtest@v1` with `path: docs/` in GitHub Actions, or add the mdtest hook from `.pre-commit-hooks.yaml`.

## Exit codes

0 means success or no blocks, 1 means a block failed, 2 means usage/configuration error, and 3 means Docker unavailable.

## Security model

Examples execute inside Docker, without host mounts, privileged mode, or Docker socket. Network access is on by default and can be disabled with `--no-network`. Treat Docker as the isolation boundary and only run trusted documentation.

## Limitations

The initial runner executes blocks independently; persistent shared state, robust container interruption, and path include/exclude configuration are not implemented yet.
