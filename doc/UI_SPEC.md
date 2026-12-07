# Dashboard UX

Use a calm, single-user desktop-first dashboard with a responsive fallback. Sidebar: Today, Jobs, Freelance, Inbox, LinkedIn, GitHub, Settings. Always show timezone and a clear Demo / Live / Paused indicator. Navigation and buttons work, not decorative placeholders.

## Today
- Header: local date, last/next runs, data freshness, disabled/failed providers, **Run dry-run** and **Pause all sending**. Actions that contact external services are visually distinct and explain consequences.
- Cards: Job emails sent, Freelance emails sent, Human replies, Interviews, Needs action. Each filters the table below; badge shows genuine interested replies and unread review items. A separate target strip shows freelance eligible/contactable/accepted versus target, and shortfall.
- Main area: activity by time with pipeline, company, action, status, source or provider receipt. Next-action sidebar sorted by deadline, then priority.
- “Tell my bot” box with interpretation preview, time-limited rules and Undo where reversible. Do not accept a command as blanket approval for unrelated external actions.

## Focus views
Jobs and Freelance have filters for date, status, geography, eligibility/intent, source and whether mail is possible. Rows open detail with provenance, approved portfolio sample, exact draft and approval history. Inbox only shows matched work threads by default, with a separate ambiguous-review count. LinkedIn shows imported job alerts, saved posts and copyable text with clear manual handoff. GitHub shows curated repos, read-only status and reviewable README diffs. Settings separates read permissions, enabled send policies, resume versions and quotas per pipeline.

## UX checks
Show meaningful empty, loading, disconnected, partial-source failure and uncertain-send states. Avoid showing a “sent” check for a saved draft. Do not reveal access tokens, personal mailbox metadata outside relevant threads, or full sensitive message content in summary cards. Controls must be keyboard-accessible with visible focus, readable contrast, and text labels in addition to status colors.
