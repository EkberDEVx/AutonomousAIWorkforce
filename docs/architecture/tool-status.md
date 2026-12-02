# Phase 5 Tool Status

## Implemented and tested

- Central tool registry and typed execution pipeline
- Filesystem read/write/edit/create/list/search/move/copy/metadata/delete
- Workspace allowlists and traversal protection
- Atomic writes and size limits
- Argument-safe Git status/diff/log/branch/create/checkout/add/commit
- Allowlisted terminal executable execution
- Docker-preferred terminal adapter with local trusted fallback
- Markdown, JSON, and CSV artifact generation
- Browser navigation domain allowlist and redirect block
- Secret redaction and persisted invocation audit
- Idempotency and tool cancellation hooks

## Registered but not executable in this increment

- DOCX generation
- XLSX generation
- PDF generation
- Full Playwright sessions, form interaction, screenshot, and download workflows
- Dataset cleaning/statistical/chart tools beyond JSON/CSV primitives

These capabilities are visible in the registry but are not falsely reported as implemented. They require tested library/session adapters before enablement.
