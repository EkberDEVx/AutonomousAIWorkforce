# Phase 6 Security

Phase 6 introduces approval persistence but does not bypass Phase 5 permission enforcement. Approval-gated operations remain blocked unless approved and unexpired. Rejection and cancellation are audited through the autonomy repository.

Memory is project-scoped and provenance/verified fields distinguish facts from assumptions. Agent messages are structured and persisted. Tool calls remain in `ToolPipeline`; agents have no host filesystem or process access. Browser, Docker, secret, and workspace restrictions remain inherited from Phase 5.
