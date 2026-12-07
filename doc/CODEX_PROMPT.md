# Copy everything below into Codex

Build **CareerPilot**, a real personal career and freelance assistant for Yash Donga, in the folder you are currently opened in. The documentation pack is the product contract. Read **AGENTS.md, PRD.md, FRD.md, ARCHITECTURE.md, DATA_MODEL.md, WORKFLOWS.md, UI_SPEC.md, SECURITY.md, TEST_PLAN.md, and IMPLEMENTATION_PLAN.md** fully before editing. Inspect the repository and preserve any existing work. If a file is unavailable, report exactly which one.

### What to deliver
Use Python/FastAPI for domain logic and storage services, SQLite with migrations, Streamlit for the owner dashboard, local Ollama for extraction and drafting, and importable n8n workflows for scheduling. Reuse an existing local n8n/Ollama instance via configuration; include safe optional isolated setup. Pin what you test. Create a functioning UI, API, fixture data and tests. Do not stop at planning or leave main UI pages as nonfunctional placeholders.

Implement a demo-first vertical slice, then complete the MVP documented in F01–F14:
1. Jobs/internships, freelance leads and tracked inbox, with proof links, deadlines, eligibility checks and deduplication. Defaults: Rajkot jobs; Rajkot/Gujarat plus suitable remote India freelance; target at least 15 qualified approaches daily only when qualified recipients exist.
2. Exact draft review, approved résumé attachment, safe Gmail transport and idempotent send receipts. Separate first-contact permissions for jobs and freelance. Manual routes go into Needs action. Do not run live sends during this build.
3. Today dashboard with drill-down counts for accepted live job/freelance sends, replies, interviews and review items; demo data is labeled and isolated. Add safe “Tell my bot” commands and pause/cap controls.
4. LinkedIn alerts and saved post cards without scraping or automated LinkedIn actions; GitHub read-only portfolio suggestions and approved work links; inbox triage and interview capture without external commitments.
5. Importable n8n workflow JSON, .env.example with placeholders, developer setup instructions for macOS, tests, fixture demo, and a live connector onboarding checklist.

### Execution and acceptance
Make a short plan, then implement in milestones without waiting for confirmation on reversible local changes. Keep external accounts disconnected by default and use dummy data for all automated tests. Don’t invent client/job sources, results, rates, dates, expertise or approvals. If online integrations cannot be verified, add the appropriate adapter and capability states, and say what still needs owner setup. Handle partial results, timeouts and duplicate sends conservatively. Validate via the actual API and dashboard entry points, run pytest and lint, and check as many T01–T15 cases as the environment permits. Update docs to reflect the actual implementation and safe cutover steps for any existing live automations.

### Finish
Summarize implemented features, changed files, exact locally tested setup/demo/test commands, test results and remaining owner-only steps. Report limitations plainly. Do not claim that real emails, account actions or scheduled production runs happened.
