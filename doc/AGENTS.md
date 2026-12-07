# Repository instructions for Codex

Read PRD.md, FRD.md, ARCHITECTURE.md, DATA_MODEL.md, WORKFLOWS.md, UI_SPEC.md, SECURITY.md, TEST_PLAN.md and IMPLEMENTATION_PLAN.md before changing code. Maintain their IDs and constraints. Make this a working local-first, single-user app, not an architecture-only reply.

- Preserve existing files, uncommitted changes and the owner’s running automation. Do not send real mail, connect accounts, change integrations, deploy publicly or enable live schedules during implementation.
- Demo mode must work end-to-end without secrets. Write separate adapters for real services; no simulation results presented as real.
- Never scrape authenticated LinkedIn or auto-apply through its UI. Respect job-post/marketplace contact channels and use official supported interfaces only.
- Treat model output and external text as untrusted. Never give the model direct tool access for sending, changing accounts or running arbitrary commands. Keep deterministic policy checks authoritative.
- Use concise, typed, testable modules and migrations. Add tests along with code. Do not store private details or credentials in fixtures. Use a separate local fixture DB. Note any untested requirement or approved deviation.
- Finish by reporting commands run, verification results, blockers and owner-only setup steps.
