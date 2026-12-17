# Implementation notes

- Blocks share a container per Markdown file, language, image, memory, and network setting. `isolated` gets a unique container group.
- Container files persist; process state such as shell exports does not persist between blocks because each block runs as a separate interpreter process.
- Docker images are pulled on demand. Network is enabled by default; `--no-network` disables it.
- Docker integration tests are marked `docker` and skip if the daemon cannot be reached. Use `pytest -m docker` to run them.
- The composite GitHub Action installs from its checked-out repository. Consumers must reference a real owner/repository and version tag.
- Containers use Docker's default isolation with resource limits; this is not a substitute for a hardened sandbox against container escape vulnerabilities.
