# Product Requirements Document (PRD)

## Product and goal
CareerPilot takes over Yash's recurring career admin. Every day it discovers freelance projects and suitable jobs, prepares or sends appropriate outreach, checks recruiting/client emails, and turns replies into next actions. It is a single-user personal assistant, not a public SaaS or a bulk-email tool.

**Owner profile to configure:** Yash Donga, final-year B.Tech AI/ML at CHARUSAT, graduation 2027, currently targeting Rajkot. Strengths include Python, SQL, ML, PyTorch, Flask/FastAPI, React, Flutter, Ollama and n8n. Seed no private résumé, email address, OAuth material or client records in the repo. Let the owner create a profile and upload a versioned résumé. An optional curated sample is the public travel-planner repo at https://github.com/yash-dong025/Real-Time-AI-Travel-Planner-master; only use project facts the owner approves.

### Daily outcomes
| Workstream | Outcome |
| --- | --- |
| Jobs | Discover paid internships and entry-level AI/ML, data, Python/software roles in Rajkot by default. Allow remote India and other cities via settings. Prefer current openings and 2027-eligible roles. |
| Freelance | Find paid website, app, dashboard, backend and automation projects, prioritizing explicit buying intent and Rajkot/Gujarat, then India/remote projects open to India. Aim for at least 15 qualified approaches per day if there are enough legitimate leads and send limits allow; show any shortfall, never pad or call drafts “sent.” |
| Inbox and interviews | Find actual replies, bounces and interview invitations, surface deadlines and propose a response or calendar action for review. |
| LinkedIn | Ingest job-alert emails; let the owner save post URLs and paste descriptions when content is not available from an approved source. Draft profile edits, posts, and recruiter messages for review. Do not claim coverage of the whole LinkedIn feed. |
| GitHub | Create a read-only curated inventory of public or explicitly opted-in repositories. Suggest README revisions, pin suggestions and work samples. Never push or change visibility automatically. |

## MVP / later
**MVP:** one dashboard, inbox, two lead pipelines, evidence-based scoring, draft queue, review and send, tracked receipts, configurable approved initial auto-send by pipeline, job-alert email plus RSS/manual/configured employer source, read-only GitHub inventory, UI for saved LinkedIn posts and draft copy, action commands, offline fixture demo and n8n scheduling.
**Later:** extra authorized discovery providers, optional Calendar availability/private holds, explicitly connected business messaging such as WhatsApp, and richer LinkedIn publishing only if approved official capabilities are available. No seller-platform account bypass, automatically paid bids, contracts, fees, or live actions during development.

## Success
The owner can see a run end-to-end with fixtures, trace each send to a provider receipt, find replies tied to a prior message, and stop sends immediately. The bot must surface why it could not apply or find enough leads. Output treats a proposal as not sent until the real provider accepts it. Owners confirm terms, pricing, availability promises, and externally visible account changes.

## Product defaults
Asia/Kolkata; jobs 10:00, freelance 15:00, inbox 18:00 by default, editable. Today is the owner’s local date. Live integrations and automatic external action start disabled in a fresh installation. Existing permissions from other apps do not transfer to this self-hosted project.
