# Tool Security Controls

- Workspace roots are allowlisted and resolved before filesystem access.
- Path traversal and absolute Git/file paths are rejected.
- Tool permissions are checked before executor dispatch.
- Secrets and authorization-like keys are redacted from invocation records.
- Terminal executables are allowlisted; shell strings are not accepted.
- Docker mode disables networking and applies CPU, memory, mount, and timeout limits.
- Browser domains are allowlisted and redirects are blocked.
- High-risk delete, commit, and publish operations require explicit permission profiles.
- Idempotency keys prevent duplicate persisted invocations.
