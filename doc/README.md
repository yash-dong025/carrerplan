# CareerPilot — documentation and Codex build pack

A personal, local-first bot for Yash Donga. These files specify the project; they are not the built application. Nothing has been connected, deployed or sent by this pack.

## Use with Codex
1. Unzip this pack into a new project folder (or copy the files into your intended repo without overwriting existing work).
2. Open that folder in Codex. Paste the contents of **CODEX_PROMPT.md** into Codex.
3. Ask Codex to run the local demo first. Review the dashboard and tests before connecting Gmail or enabling schedules with live sending.
4. If you already run n8n and Ollama, reuse them via configuration. Do not overwrite your existing n8n project or live ChatGPT automations.

| File | What it does |
| --- | --- |
| AGENTS.md | Rules Codex should follow throughout implementation |
| PRD.md | Goals, workflows, limits, and release priorities |
| FRD.md | Functional requirements and behavior by feature |
| ARCHITECTURE.md | Component boundaries, integration and recovery design |
| DATA_MODEL.md | SQLite tables, lifecycle states and dashboard metrics |
| WORKFLOWS.md | n8n jobs, schedules and explicit live gates |
| UI_SPEC.md | Pages, layout and important empty/error states |
| SECURITY.md | Permissions, credentials and external content handling |
| TEST_PLAN.md | Acceptance tests and launch checks |
| IMPLEMENTATION_PLAN.md | Milestones, artifacts and definition of done |
| CODEX_PROMPT.md | Copy-and-paste build instruction |

Defaults are configurable, not historical facts about availability or permanent user preferences. The documents take precedence over convenience choices; mark unresolved issues rather than inventing results.
