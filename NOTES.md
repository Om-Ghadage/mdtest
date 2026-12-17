# Notes

- To keep the first implementation small, blocks currently run in independent containers; shared per-file state is deferred.
- `isolated` is parsed and recorded; all blocks currently use the same isolated execution behavior.
- Timeout detection currently bounds the client worker but backend container termination on timeout needs further hardening.
- Config path include/exclude globs are not implemented.
- GitHub Action and CI are present as initial templates and require a published repository owner/ref before use.
- Full verification may be limited by Docker daemon availability and package index access.
