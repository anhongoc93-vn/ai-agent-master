# AI-Agent-Master

A **Claude Code template repository** — a curated collection of production-grade **agents, policies, rules, skills, commands, and references** that are reusable across projects. Point Claude Code at this repo and it inherits a battle-tested playbook for infra, security, backup, observability, product/PM, and delivery.

---

## What's inside

Everything is plain Markdown under `.claude/`, wired together by a single entry point:

- **`CLAUDE.md`** — the entry file Claude reads first. It `@`-includes the always-on pieces (policies, rules, core skills, key references) into every session.
- **Policies & Rules** — mandatory guardrails (write-guard, plan-review, token discipline, multi-agent limits, naming/structure conventions).
- **Skills** — packaged know-how for a kind of task; some auto-trigger, some are invoked as `/name`.
- **Commands** — task workflows you run explicitly with `/name` (e.g. `/cicd`, `/oss-blueprint`).
- **References** — deep, on-demand knowledge (auth flows, RBAC, Docker, backup blueprints, migration playbooks). Loaded when relevant, not always-on.
- **Agents** — role personas (Project Manager, UI/UX Designer) for planning and design work.

> **Design principle:** context is a public good. Only genuinely always-relevant material is `@`-included in `CLAUDE.md`; everything else is discovered/loaded on demand. See [`.claude/rules/skill-authoring.md`](.claude/rules/skill-authoring.md).

---

## Quick start

1. Clone this repo (or copy `.claude/` + `CLAUDE.md` into your project).
2. Open the project in **Claude Code**. It reads `CLAUDE.md` automatically.
3. Use it:
   - **Commands** → type `/name` (e.g. `/harden`, `/repo-scan`, `/diagram-design`).
   - **Skills** → invoke `/name`, or just describe the task (auto-trigger ones activate on their triggers).
   - **References** → no action needed; the relevant one loads when you work in that area.

---

## Repository layout

```
AI-Agent-Master/
├── CLAUDE.md                 # Entry point — @-includes the always-on set
├── README.md                 # This file
└── .claude/
    ├── agents/               # Role personas (PM, UI/UX)
    ├── skills/policies/       # write-guard, plan-review (MANDATORY)
    ├── skills/               # Task know-how (auto-trigger or /invoke)
    ├── rules/                # token discipline, multi-agent, naming, structure, skill-authoring
    ├── commands/             # /name workflows
    └── references/           # On-demand deep knowledge + explainers
```

---

## Policies & Rules (guardrails)

| File | Purpose |
|---|---|
| `skills/policies/write-guard.md` | **MANDATORY** — no delete/overwrite/edit without an explicit, specific request |
| `skills/plans/plan.md` | Plan-review policy — keep `.claude/plans/` in sync with reality |
| `rules/token.md` | Token discipline — concise output, scoped tool use, prompt-cache hygiene |
| `rules/multi-agent.md` | Parallel fan-out — cap 5 concurrent agents, batch beyond that |
| `rules/naming-conventions.md` | Cache keys, DB, queues, events, env vars, routes |
| `rules/project-structure.md` | Standard Go layered layout |
| `rules/skill-authoring.md` | How to write skills/commands/references to spec |

---

## Skills

| Skill | What it does |
|---|---|
| `diagram-design` | Editorial HTML/SVG diagrams (architecture, flow, sequence…) as one self-contained file |
| `device-fingerprint` | FingerprintJS + Go — anti-abuse / rate-limit-bypass defense |
| `monitoring` | Prometheus + Grafana + exporters + Telegram alerting |
| `payment-gateway` | SePay + VietQR implementation guide |
| `prod-incident` | Production incident response playbook (4 diagnosis patterns) |
| `rabbitmq` | Go MQ integration — workers + retry + DLQ, graceful fallback |
| `ha` | High-availability VPS failover, Jenkins-orchestrated (any stack) |
| `jenkins` | Jenkins as CI/CD + cron-automation + REST-API data source |
| `obsidian` | Smart Obsidian vault usage (10 principles) |
| `progressive-disclosure` | Design skills/docs in tiers so context loads only when needed |

---

## Commands

**Product & delivery**
| Command | Purpose |
|---|---|
| `/build` | Feature & product builder (discovery → PRD → plan → handoff) |
| `/spec` | Specification-driven development |
| `/ai-eval-pipeline` | CI/CD for LLM quality (golden dataset → baseline gate → nightly → alert) |
| `/rag` | Build & tune a RAG pipeline — optimize each of the 5 stages, not just the LLM |
| `/architecture-plan` | Generate `ARCHITECTURE.md` grounded strictly in source |
| `/oss-blueprint` | Reverse-engineer an OSS repo into a rebuild blueprint |
| `/system-design` | Solve a system-design problem (4-step + multi-agent fan-out) |
| `/unit-tests` | Language-agnostic unit-test generator |

**Infra & DevOps**
| Command | Purpose |
|---|---|
| `/cicd` · `/cicd` (ai) · (packages) | Production CI/CD — GitHub Actions + Docker + GHCR + VPS |
| `/ssh-vps` | SSH + GitHub + VPS deploy (dev & prod) |
| `/harden` | VPS hardening (SSH keys, firewall, fail2ban, non-root, proxy) |
| `/db-index` | Database indexing strategy (Postgres/MySQL/Mongo) |

**Backup, observability**
| Command | Purpose |
|---|---|
| `/cdc-backup` | Event-driven near-real-time backup (CDC/Outbox → Queue → Worker → Storage) |
| `/google-drive-backup` | Self-service DB/uploads/config backup to Google Drive |
| `/monitoring` · `/observability` | Metrics/Grafana; metrics·logs·traces·SLO (stack-agnostic) |
| `/logging` · `/logging-observability` | Structured logging best practices |

**Security**
| Command | Purpose |
|---|---|
| `/repo-scan` | Pre-trust audit of a freshly-cloned OSS repo (secrets, malware, CVEs) |
| `/security-review-pro` | AI security review (find → adversarially filter → report) |
| `/pentest-suite` | Authorized recon-to-report pipeline — 5 core tools + a large AI-agent arsenal (auto web recon/reNgine, OSINT/CTI, AI orchestrators/EVA·Cybermes·CyberStrikeAI, GenAI red-team/PyRIT, white-box source audit, purple-team detection) + remediation library (4.A–I) + full report deliverable |
| `/device-fingerprint` | Add device fingerprinting to an app |

**Frontend & SEO**
| Command | Purpose |
|---|---|
| `/frontend` | Audit + fix frontend, emit a report |
| `/responsive` | Responsive UI across all screens — container queries, `clamp()`, intrinsic grid, `dvh`, viewport test matrix |
| `/seo` · `/seo-pro` | Launch checklist; universal SEO + GEO/AEO engine |

**Motion & design craft** (`commands/animation/`)
| Command | Purpose |
|---|---|
| `/apple-design` · `/emil-design-eng` | Fluid/physical motion principles; UI-polish & animation-decision philosophy |
| `/improve-animations` · `/review-animations` | Read-only motion audit → plans; high-bar review of animation diffs |
| `/animation-vocabulary` | Reverse-lookup glossary — describe an effect, get its name |

---

## References (on-demand)

**Auth & access**
- `auth-flow.md` — JWT + rotating refresh + Redis blacklist (incl. the localhost-OK / IP-Prod cookie-failure playbook)
- `RBAC.md` — Role-Based Access Control end-to-end

**Infra, deploy & ops**
- `deploy-workflow.md` · `docker.md` · `domain-ssl-checklist.md` · `multi-app-infra.md`
- `k8s-dashboard-domain-setup.md` · `vps-k3s-migration-playbook.md` · `sonarqube.md`

**Backup & payment**
- `backup/push-backup-gdrive.md` · `backup/pull-backup-gdrive.md`
- `sepay-integration-playbook.md`

**Design & patterns**
- `system-design-patterns.md` — deep-dive library of system-design patterns (companion to `/system-design`)

**Samples & explainers**
- `ARCHITECTURE.md` — sample `/architecture-plan` output (Trello Clone, 27 sections)
- `backup/frontend-report.md` — sample `/frontend` audit report (real React+Vite run)
- `auth-flow-explained.md`, `frontend-flow.md`, `logging-flow.md`, `repo-scan-flow.md`, `unit-tests-flow*.md`, `unit-tests-demo.md` — plain-language "how it works" walkthroughs & demos

---

## Agents

| Agent | Role |
|---|---|
| `project-manager` | Discovery → prioritize → OKR/outcomes → spec → delivery → ship-check → retro |
| `ui-ux-designer` | Wireframes, design tokens, accessibility (WCAG 2.1 AA), states |

---

## Adding a new skill / command

Follow [`.claude/rules/skill-authoring.md`](.claude/rules/skill-authoring.md):
1. `name` lowercase-hyphen (no "claude"/"anthropic"); `description` in third person with clear triggers.
2. SKILL.md body ≤ 500 lines; push detail to one-level-deep reference files.
3. `@`-include in `CLAUDE.md` **only** if it must be always-on — otherwise let it be discovered on demand.

---

## Conventions

- **Write-guard is always on** — Claude won't delete/overwrite/edit without an explicit, specific instruction in the current prompt.
- **Grounded, not guessed** — architecture/blueprint outputs cite real `file:line`; unknowns are marked, not fabricated.
- **Vietnamese + English** — many playbooks are written bilingually; that's intentional.
