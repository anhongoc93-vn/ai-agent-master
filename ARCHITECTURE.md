# Trello Clone — System Architecture

> Official architecture document. Grounded strictly in the source code of the three repositories in this workspace: `Trello-Clone-Backend`, `Trello-Clone-Frontend`, `Trello-Clone-Infra`. Where a claim could not be verified in code, it is marked `> Not Found`.

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Tech Stack](#2-tech-stack)
3. [Folder Structure](#3-folder-structure)
4. [System Architecture](#4-system-architecture)
5. [Module Breakdown](#5-module-breakdown)
6. [Request Flow](#6-request-flow)
7. [Authentication](#7-authentication)
8. [Authorization](#8-authorization)
9. [Database](#9-database)
10. [API Architecture](#10-api-architecture)
11. [Business Flow](#11-business-flow)
12. [Dependency Graph](#12-dependency-graph)
13. [External Services](#13-external-services)
14. [Configuration](#14-configuration)
15. [Logging](#15-logging)
16. [Error Handling](#16-error-handling)
17. [Security](#17-security)
18. [Performance](#18-performance)
19. [Scalability](#19-scalability)
20. [Deployment](#20-deployment)
21. [Testing](#21-testing)
22. [Coding Convention](#22-coding-convention)
23. [Design Pattern](#23-design-pattern)
24. [Strengths](#24-strengths)
25. [Technical Debt](#25-technical-debt)
26. [Improvement Proposal](#26-improvement-proposal)
27. [Appendix](#27-appendix)

---

## 1. Project Overview

**Domain**: a Trello-style Kanban project-management SaaS — Workspaces → Boards → Lists → Cards, with checklists, custom fields, labels, comments, reactions, attachments, activity feed, and notifications. It also ships a platform-admin console, a public marketing landing site, an AI-backed Zalo chatbot, and a self-service database/storage backup system with Google Drive as the offsite target.

**Overall architecture**: **modular monolith**, not microservices. One Express API process (`Trello-Clone-Backend`) owns all business domains as feature-sliced modules under `src/modules/*`, all backed by one shared PostgreSQL database via one Prisma schema. There is no service-to-service network boundary between domains — module boundaries are folder/import boundaries only, not deployment boundaries.

**Presentation tier**: three separate frontend applications in one npm-workspaces monorepo (`Trello-Clone-Frontend`):
- `apps/user` — the end-user Kanban app (React 18 + Vite SPA).
- `apps/admin` — the platform-admin console (React 18 + Vite SPA).
- `apps/landing` — the public marketing site (Next.js 14, server-rendered on every request).
- `packages/ui` — a shared library (design tokens, theming, `AuthProvider`, API client factory, permission hooks, a small component kit) consumed by `apps/user` and `apps/admin`.

**Infrastructure**: one Docker Compose stack per VPS (`Trello-Clone-Infra`) — no Kubernetes/Swarm. A single nginx **edge gateway** sits behind Cloudflare and routes by subdomain to the four app-tier containers plus MinIO and Grafana. A separate Compose overlay adds a full observability stack (Prometheus/Grafana/Loki/Tempo/Alertmanager).

**Data stores**: PostgreSQL 16 (system of record, via Prisma ORM), Redis 7 (JWT-blacklist, permission cache, BullMQ broker, OAuth state), MinIO (S3-compatible object storage for attachments/avatars/logos/backups).

---

## 2. Tech Stack

### Backend (`Trello-Clone-Backend`)

| Concern | Technology | Version (from `package.json`) |
|---|---|---|
| Runtime | Node.js | 20 (alpine, Docker base image) |
| Framework | Express | ^4.21.2 |
| ORM | Prisma / `@prisma/client` | ^5.22.0 |
| Validation | Zod | ^3.24.1 |
| Auth | `jsonwebtoken` (access tokens) + opaque hashed refresh tokens + `bcryptjs` (password hashing) | — |
| Realtime | Socket.io | ^4.8.3 |
| Background jobs | BullMQ (Redis-backed) | ^5.78.0 |
| Cache/broker client | `ioredis` | — |
| Object storage client | `minio` | — |
| Email | `nodemailer` | — |
| Logging | `pino` + `pino-http` | pino ^10.3.1 |
| Metrics | `prom-client` | ^15.1.3 |
| Tracing | `@opentelemetry/sdk-node`, `auto-instrumentations-node`, `exporter-trace-otlp-http` | — |
| Backup destination | `googleapis` (Google Drive v3, OAuth2) | — |
| AI chatbot | DeepSeek Chat Completions API (raw `fetch`, no SDK) | — |
| Messaging bot | Zalo Bot API (raw `fetch`, no SDK) | — |

### Frontend (`Trello-Clone-Frontend`)

| Concern | Technology | Version |
|---|---|---|
| Monorepo | npm workspaces (`packages/*`, `apps/*`) | — |
| UI library | React | ^18.3.1 |
| Bundler (`user`/`admin`) | Vite | ^5.4.8 |
| Framework (`landing`) | Next.js (App Router, `output: standalone`) | 14.2.15 |
| Server state | `@tanstack/react-query` | — |
| Routing | React Router | 6 |
| HTTP client | Axios (via shared `createApi()` factory) | — |
| Realtime client | `socket.io-client` | — |
| Drag & drop | `@dnd-kit/core` ^6.1.0, `@dnd-kit/sortable` ^8.0.0, `@dnd-kit/utilities` ^3.2.2 | — |
| Icons | `lucide-react` | — |
| Markdown rendering | `marked` + `dompurify` (sanitized) | — |
| Styling | CSS custom properties (design tokens) + inline styles; **no Tailwind, no CSS-in-JS library** | — |

### Infra (`Trello-Clone-Infra`)

| Concern | Technology |
|---|---|
| Orchestration | Docker Compose (single project per VPS; no k8s/Swarm) |
| Edge reverse proxy | nginx (`gateway.conf`), subdomain-based routing, behind Cloudflare |
| Per-app reverse proxy | nginx inside each SPA container (`/api`, `/socket.io` → `api:4000`) |
| Metrics | Prometheus v2.53.0 |
| Alerting | Alertmanager v0.27.0 → Telegram |
| Dashboards | Grafana 11.1.0 (bound to `127.0.0.1:3001`, not public) |
| Host metrics | node_exporter v1.8.1, postgres_exporter v0.15.0, redis_exporter v1.62.0 |
| Logs | Loki 3.1.0 + Promtail 3.1.0 |
| Traces | Tempo 2.5.0 |
| TLS | Wildcard cert (Cloudflare-origin) for most subdomains; separate Let's Encrypt cert for `bot.trello-clone.online` (DNS-only, bypasses Cloudflare) |

### Auth/Authorization/Validation/Logging (cross-cutting, backend)

JWT (HS256, `jsonwebtoken`) + Redis JTI blacklist + refresh-token rotation with reuse detection · custom RBAC (system/workspace/board tiers) via `Role`/`Permission`/`RolePermission`/`UserRole` Prisma models · Zod request validation at the controller layer · `pino` structured JSON logs with OTel trace-id correlation.

### CI/CD

> Not Found — no `.github/workflows/`, no other CI config file, and no test runner config exist in any of the three repos.

---

## 3. Folder Structure

### Backend — `Trello-Clone-Backend/src/`

| Folder | Purpose (verified from contents) |
|---|---|
| `config/` | Singleton infra clients + env validation: `env.js` (Zod-validated `process.env`), `db.js` (Prisma client singleton + health check), `redis.js` (ioredis singleton), `minio.js` (two MinIO clients — internal + public-presign — plus bucket policy setup). |
| `middleware/` | `authenticate.js` (JWT verification), `authorize.js` (RBAC permission gate + sensitive-action audit logging), `errorHandler.js` (global error handler, 404 handler, `ah()` async-route wrapper), `sanitize.js` (strips control chars from `req.body` strings, skips password/token/secret/otp/code fields). |
| `modules/` | 21 feature-sliced modules, each following `*.routes.js → *.controller.js → *.service.js (→ *.schema.js)`. See §5. |
| `realtime/` | Socket.io server bootstrap, JWT auth-on-connect, room management (`user:<id>`, `board:<id>`), `emitToBoard`/`emitToUser` helpers used by services. |
| `queues/` | BullMQ infra: dedicated Redis connection, 3 queues (`email`, `reminders`, `backup`) + their workers, worker bootstrap gated by `ENABLE_WORKERS`. |
| `observability/` | `logger.js` (pino + redaction + trace-id mixin), `httpLogger.js` (`pino-http`, skips `/metrics`/`/health`), `metrics.js` (Prometheus custom metrics + middleware), `tracing.js` (OpenTelemetry Node SDK, preloaded via `node --import`). |
| `db/` | One-off Node scripts (not Express routes): `seed.js` (RBAC catalog + super-admin seed) and `demo-seed.js` (idempotent Vietnamese demo dataset). |
| `lib/` | Shared utilities: `errors.js` (`AppError` + factories), `position.js` (fractional-index drag-and-drop ordering), `mailer.js` (nodemailer, JSON transport fallback in dev), `emailTemplates.js`, `notifyPrefs.js`. |

### Frontend — `Trello-Clone-Frontend/`

```
apps/
  user/src/       pages/ (routes), components/, lib/ (api client, React Query hooks, socket)
  admin/src/      pages/ (admin routes), components/ (incl. RequirePermission gate), lib/
  landing/app/    Next.js App Router — layout.jsx, page.jsx, content.js (CMS fetch), sitemap/robots
packages/
  ui/src/         tokens.js, theme.jsx, auth.jsx, api.js, permissions.js, components.jsx (shared kit)
```

`apps/user` and `apps/admin` alias `@trello/ui` directly to `packages/ui/src` (source, not a build artifact) in their Vite configs, and dedupe `react`/`react-dom` to the workspace root.

### Infra — `Trello-Clone-Infra/`

```
docker-compose.yml               base stack: gateway, postgres, redis, minio, api, 3 frontends
docker-compose.monitoring.yml    overlay: prometheus, alertmanager, grafana, exporters, loki, tempo
nginx/gateway.conf                edge reverse proxy, subdomain routing
monitoring/                       prometheus.yml, alertmanager.yml, rules/, grafana provisioning
Makefile                          dev / prod / migrate / seed / health / logs targets
```

---

## 4. System Architecture

```mermaid
flowchart TD
    Browser[Browser] -->|HTTPS| CF[Cloudflare]
    CF --> GW["gateway (nginx :80/:443)"]

    GW -->|"Host: app.*"| FEUser["frontend-user (nginx SPA) :8080"]
    GW -->|"Host: admin.*"| FEAdmin["frontend-admin (nginx SPA) :8081"]
    GW -->|"Host: root"| Landing["landing (Next.js SSR) :3000"]
    GW -->|"Host: media.*"| MinIO[("MinIO :9000")]
    GW -->|"Host: bot.*"| API["API (Express :4000)"]
    GW -->|"Host: internal.*"| Grafana["Grafana :3000"]

    FEUser -->|"/api/*, /socket.io/*"| API
    FEAdmin -->|"/api/*, /socket.io/*"| API
    Landing -->|"/api/landing"| API

    API --> PG[("PostgreSQL 16\n(Prisma ORM)")]
    API --> Redis[("Redis 7\nJTI blacklist / perms cache / BullMQ broker")]
    API --> MinIO
    API --> Workers["BullMQ Workers\n(email, reminders, backup)\n— in-process"]
    Workers --> Redis

    API -->|OTLP traces| Tempo[Tempo]
    API -->|/metrics scrape| Prometheus[Prometheus]
    API -->|stdout JSON logs| Promtail --> Loki
    Prometheus --> Grafana
    Loki --> Grafana
    Tempo --> Grafana
    Prometheus --> Alertmanager --> Telegram[Telegram]

    API --> GDrive[("Google Drive API\n(backup destination)")]
    API --> DeepSeek[("DeepSeek Chat API")]
    API --> ZaloAPI[("Zalo Bot API")]
    API --> SMTP[("SMTP\n(Nodemailer)")]
```

**Component notes**:
- `api` is the only service that joins both the `frontend` and `backend` Docker networks — it is the sole bridge between the public-facing tier and the data tier.
- Every app-tier container (`gateway`, `frontend-user`, `frontend-admin`, `landing`) is *also* attached to the `backend` network in the current compose file, so the network split is not a hard isolation boundary (neither network is `internal: true`) — Postgres/Redis/MinIO are simply never published to the host.
- BullMQ workers run **inside the same `api` process** (gated by `ENABLE_WORKERS`), not as a separate deployable service — see §19.

---

## 5. Module Breakdown

All 21 backend modules live at `src/modules/<name>/`, mounted under `/api/*` in `src/app.js`. Unless noted, every router calls `.use(authenticate)`.

| Module | Purpose | Key routes |
|---|---|---|
| `auth` | Registration/login/refresh/logout, first-run super-admin setup, password reset. | `POST /auth/{register,login,renew,logout,logout-all}`, `POST/GET /auth/{setup,setup-status}`, `POST /auth/{forgot,reset}-password` |
| `users` | Public profile lookup, `/me` composite, user search. | `GET /users/:id/profile`, `GET /me`, `GET /users/search` |
| `workspaces` | Workspace CRUD, membership + role management, invites, logo upload. Home of `assertWorkspaceAccess`, the authorization primitive most other modules depend on. | `GET/POST /workspaces`, member/invite sub-routes |
| `boards` | Board CRUD, copy, star, background image, membership; re-exports label/custom-field/card-template routes from other modules. | `GET/POST /boards`, `/boards/:id/{members,labels,custom-fields,card-templates}` |
| `lists` | List CRUD, reorder, copy, cross-board move, archive-all-cards. | `GET/POST /lists`, `/lists/:id/{sort,copy,move,archive-cards}` |
| `cards` | Card CRUD/move/duplicate/watch; aggregation point re-exporting comments/labels/members/checklists/attachments/activity/custom-field routes. | `GET/POST /cards`, 16 endpoints total under `/cards/:id/*` |
| `comments` | Update/delete a comment (create/list exposed via `cards`). | `PATCH/DELETE /comments/:id` |
| `labels` | Update/delete a label (list/create exposed via `boards`). | `PATCH/DELETE /labels/:id` |
| `checklists` | Checklist + item CRUD, "convert item to card". | `/checklists/:id/*`, `/checklist-items/:id/*` |
| `customFields` | Board-level field definitions + per-card values. | `PATCH/DELETE /custom-fields/:id` (list/create via `boards`, values via `cards`) |
| `reactions` | Emoji toggle-reaction on a card or comment. | `POST /reactions/toggle` |
| `attachments` | Presigned MinIO uploads, metadata CRUD, download. | `GET /attachments/:id/download`, `DELETE /attachments/:id` (presign/create/list via `cards`) |
| `notifications` | In-app notification list/unread-count/read/delete; also exports the shared `notify()` used across the codebase. | `GET /notifications`, `/notifications/{unread-count,read-all,:id/read,:id}` |
| `activity` | Read-only per-card/board audit trail. **No routes/controller of its own** — exposed via `GET /cards/:id/activity`. | — |
| `rbac` | Permission/role resolution (Redis-cached) + audit-log writer. **No routes of its own** — consumed by `authorize` middleware and `admin` module. | — |
| `search` | Cross-entity search (boards/cards). | `GET /search?q=` |
| `admin` | Platform-admin console backend: stats, user management, RBAC assignment, workspace admin ops, storage, system health/config, audit log, landing content. Every route also wrapped in `authorize(<permission>)`. | 25+ endpoints under `/admin/*` |
| `me` | Self-service profile/settings/avatar/dashboard/sessions; delegates password change and session listing to `auth`. | `PATCH/DELETE /me`, `/me/{avatar,settings,dashboard,sessions}` |
| `landing` | Public marketing content (editable via `admin`). **Public, unauthenticated.** | `GET /landing` |
| `backup` | DB/uploads/config backup runs + Google Drive OAuth integration. | `authenticate`+`authorize` routes under `/admin/backup/*`; one public OAuth callback at `/backup/oauth/callback` |
| `zalo` | Zalo bot webhook + AI chatbot integration. **Public, unauthenticated.** | `POST /zalo/webhook`, `GET /zalo/{set-webhook,webhook-info}` |

**Frontend equivalents**:
- `apps/user` pages map roughly 1:1 to the domain: Workspaces → WorkspaceBoards → BoardView (the core Kanban screen, DnD + filters + bulk actions) → CalendarView, plus Dashboard/Profile/Settings/Auth.
- `apps/admin` pages mirror the `admin`/`backup`/`rbac` backend surface: Users, Workspaces, Roles, Monitoring, SystemSettings, Landing, Storage, Audit, Backup, Setup (first-run wizard).

---

## 6. Request Flow

Traced end-to-end for `POST /api/cards` (create card):

1. **Mount**: `src/app.js` → `app.use("/api/cards", cardsRouter)`.
2. **Router middleware**: `cardsRouter.use(authenticate)` applies to every card route.
3. **`authenticate`** (`src/middleware/authenticate.js`): reads the `Authorization: Bearer` header → `verifyAccessToken()` (JWT verify) → checks Redis key `revoked_jti:<jti>` → loads the `User` row (must be `isActive`) → compares `tokenVersion` → loads role keys → sets `req.user = { id, tokenVersion, jti, exp, roles }`.
4. **`ah()` wrapper** (`errorHandler.js`): wraps the async controller so any thrown/rejected error is forwarded to `next(err)` instead of crashing the process.
5. **Controller** (`cards.controller.js`): `createCardSchema.parse(req.body)` (Zod validation) → calls the service → `res.status(201).json(result)`.
6. **Service** (`cards.service.js`):
   - Resolves `listId → {boardId, workspaceId}`.
   - **Authorization**: `assertWorkspaceAccess(userId, workspaceId, "ws_member")` — throws `NotFound`/`Forbidden` from `lib/errors.js` if the check fails.
   - Business rule check: list WIP limit.
   - Computes card `position` (fractional-index).
   - **Prisma transaction**: increments `Board.cardSeq` and creates the `Card` row in one transaction.
   - Side effects (non-transactional, fire-and-forget): `prisma.activity.create` + `emitToBoard(boardId, "card:created", card)` (Socket.io broadcast to the `board:<id>` room).
7. **Response**: raw JSON object, `201`, no envelope wrapper (see §10).
8. **Error path**: a `ZodError` or thrown `AppError` is caught by `ah()` → forwarded to the global `errorHandler` mounted last in `app.js`.

**Frontend counterpart**: `apps/user`'s `useCreateCard` React Query mutation hook (`lib/boardData.js`) POSTs via the shared `createApi()` axios instance (Bearer token attached by a request interceptor), then invalidates the `['board'|'lists'|'cards', boardId]` query keys on success — while every *other* connected client for the same board receives the `card:created` Socket.io event and invalidates the same keys, converging both clients to the same state (see §11).

---

## 7. Authentication

JWT access token + opaque, hashed, rotating refresh token — implemented in `src/modules/auth/{auth.service.js,tokens.js}`.

**Access token** (`tokens.js`): signed with `jsonwebtoken`, default algorithm **HS256**, secret `env.JWT_SECRET` (required, no default). Expiry `env.ACCESS_TOKEN_TTL` (default `15m`). Claims: `user_id`, `token_version`, `jti` (uuid v4, one per access token), plus standard `iat`/`exp`.

**Refresh token**: a raw `uuidv4()` — **not a JWT**. Stored as an **httpOnly cookie** (`refresh_token`, path `/api/auth`, `sameSite: strict`, `secure` gated by `COOKIE_SECURE` env — **default `false`**), `maxAge` = `REFRESH_TOKEN_TTL_DAYS` (default 7). Server-side, only the **SHA-256 hash** of the raw value is stored, in the `RefreshToken` table (`tokenHash`, `jti`, `expiresAt`, `used`, `userAgent`, `ipAddress`).

**Rotation + reuse detection** (`auth.service.js`, `renew()`):
1. Hash the incoming cookie, look up `RefreshToken` by `tokenHash`.
2. Not found / expired → `401 INVALID_REFRESH`.
3. **`used === true`** (i.e. this token was already redeemed once) → reuse detected: revoke **all** refresh tokens for the user, bump `User.tokenVersion`, invalidate the Redis perms cache, log `auth.refresh.reuse_detected` → `401 REFRESH_REUSE` (forces full re-login on every device).
4. Otherwise: mark the current record `used: true`, issue a brand-new access+refresh pair.

**`tokenVersion` mechanism**: embedded in every access token; `authenticate` middleware rejects (`401 TOKEN_VERSION_MISMATCH`) if it no longer matches `User.tokenVersion`. Bumped by `revokeAllForUser()` — called on refresh-reuse, `logoutAll`, `resetPassword`, `changePassword` — instantly invalidating every outstanding access token across all devices, even ones not yet expired.

**JTI blacklist**: Redis key `revoked_jti:<jti>`, TTL = remaining seconds until the token's natural `exp` (auto-expires exactly when the token would have anyway). Written on `logout()`.

**Password hashing**: `bcryptjs`, cost factor `10`.

**Password reset**: reset token = two concatenated UUIDs (dashes stripped); only its SHA-256 hash is stored in Redis (`pwreset:<hash>` → userId, TTL 3600s). `requestPasswordReset` always returns `{status:"ok"}` regardless of whether the email exists (anti-enumeration).

**Frontend**: access token lives in a **module-level JS variable, in memory only** (`packages/ui/src/api.js` — explicit comment: "never localStorage"). An axios response interceptor auto-refreshes on `401` (deduped across concurrent requests via a shared in-flight promise) by POSTing `/auth/renew` (cookie-authenticated), then retries the original request once.

---

## 8. Authorization

Custom RBAC across three conceptual tiers, all implemented through one `UserRole` join table with a nullable `tenantId`:

1. **System roles** (`tenantId = null`): `super_admin`, `admin`, `support`, `user`.
2. **Workspace roles** (`tenantId = workspaceId`): `ws_owner` > `ws_admin` > `ws_member` > `ws_guest` (ranked). The workspace's `ownerId` is always treated as `ws_owner`; otherwise the highest-ranked matching `UserRole` row wins.
3. **Board roles**: seeded as roles (`board_admin`, `board_member`, `observer`) *and* as a `BoardMember.role` enum column — **but board/card access is not actually derived from `BoardMember.role`**. `assertBoardAccess()` explicitly delegates to `assertWorkspaceAccess()` with an in-code comment: *"Board access derives from its workspace membership (MVP rule)."* `BoardMember.role` currently exists in the schema/API only for the board-members list UI, not for permission decisions.

**`authorize(permission)` middleware** (`src/middleware/authorize.js`):
- `super_admin` role → unconditional bypass of every permission check.
- Otherwise, resolves the user's permission set via `getUserPermissions()` (Redis-cached 300s under `perms:<userId>`, falling back to a DB join `Permission → RolePermission → Role → UserRole`).
- Missing permission → `403`.
- Sensitive actions (`system.impersonate`, `users.delete`, `roles.assign`, `workspaces.lock`, etc.) are additionally written to the `AccessAudit` audit log even on success; non-sensitive allows are not audited.

**Audit log**: `AccessAudit` model, written fire-and-forget via `logAudit()` — never blocks or throws on failure. Confirmed call sites: login success/failure, refresh-reuse detection, super-admin setup, password-reset request/completion, and every `authorize()` check (allowed + denied).

**Frontend gating**: `usePermission()` (`packages/ui/src/permissions.js`) — explicit comment: *"FE permission gate — UX only. Backend re-checks every mutation."* The admin app additionally gates entire routes via `<RequirePermission permission=… role=…>`, redirecting non-authorized users to a `NotAuthorized` screen — but this is UX convenience only, not a security boundary.

---

## 9. Database

PostgreSQL 16 via Prisma ORM (`prisma/schema.prisma`, 503 lines, 29 models). **No soft-delete field exists anywhere** (no `deletedAt` in any model — confirmed by grep) — all deletions are hard deletes, mostly `onDelete: Cascade`. 11 sequential migrations exist under `prisma/migrations/`, confirming real migration history rather than a single fresh schema.

```mermaid
erDiagram
    USER ||--o{ REFRESH_TOKEN : has
    USER ||--o{ USER_ROLE : holds
    ROLE ||--o{ USER_ROLE : "assigned via"
    ROLE ||--o{ ROLE_PERMISSION : has
    PERMISSION ||--o{ ROLE_PERMISSION : grants
    USER ||--o{ WORKSPACE : owns
    WORKSPACE ||--o{ WORKSPACE_INVITE : has
    WORKSPACE ||--o{ BOARD : contains
    BOARD ||--o{ LIST : contains
    BOARD ||--o{ LABEL : defines
    BOARD ||--o{ CUSTOM_FIELD : defines
    BOARD ||--o{ ACTIVITY : logs
    BOARD ||--o{ BOARD_MEMBER : has
    USER ||--o{ BOARD_MEMBER : joins
    BOARD ||--o{ BOARD_STAR : "starred by"
    USER ||--o{ BOARD_STAR : stars
    LIST ||--o{ CARD : contains
    CARD ||--o{ CARD_MEMBER : assigned
    USER ||--o{ CARD_MEMBER : "is assignee"
    CARD ||--o{ CARD_WATCHER : watched
    USER ||--o{ CARD_WATCHER : watches
    CARD ||--o{ CARD_LABEL : tagged
    LABEL ||--o{ CARD_LABEL : tags
    CARD ||--o{ CUSTOM_FIELD_VALUE : has
    CUSTOM_FIELD ||--o{ CUSTOM_FIELD_VALUE : valued
    CARD ||--o{ CHECKLIST : has
    CHECKLIST ||--o{ CHECKLIST_ITEM : contains
    CARD ||--o{ COMMENT : has
    USER ||--o{ COMMENT : authors
    CARD ||--o{ ATTACHMENT : has
    USER ||--o{ ATTACHMENT : uploads
    CARD ||--o{ ACTIVITY : logs
    USER ||--o{ ACTIVITY : acts
    CARD ||--o{ REACTION : "reacted on"
    COMMENT ||--o{ REACTION : "reacted on"
    USER ||--o{ REACTION : reacts
    USER ||--o{ NOTIFICATION : receives
    USER ||--o{ ACCESS_AUDIT : acts

    USER { uuid id PK
        string email UK
        string passwordHash
        int tokenVersion
        bool isActive }
    ROLE { int id PK
        string key UK
        bool isSystem }
    PERMISSION { int id PK
        string key UK
        string resource
        string action }
    WORKSPACE { uuid id PK
        uuid ownerId FK
        string visibility
        bool isLocked }
    BOARD { uuid id PK
        uuid workspaceId FK
        string visibility
        bool archived
        int cardSeq }
    LIST { uuid id PK
        uuid boardId FK
        float position
        int wipLimit }
    CARD { uuid id PK
        uuid listId FK
        int number
        float position
        date dueDate }
    LABEL { uuid id PK
        uuid boardId FK
        string color }
    CUSTOM_FIELD { uuid id PK
        uuid boardId FK
        string type }
    CHECKLIST { uuid id PK
        uuid cardId FK }
    CHECKLIST_ITEM { uuid id PK
        uuid checklistId FK
        bool done }
    COMMENT { uuid id PK
        uuid cardId FK
        uuid authorId FK }
    ATTACHMENT { uuid id PK
        uuid cardId FK
        string key }
    ACTIVITY { uuid id PK
        uuid boardId FK
        uuid cardId FK
        uuid actorId FK }
    REACTION { uuid id PK
        uuid cardId FK
        uuid commentId FK
        uuid userId FK
        string emoji }
    NOTIFICATION { uuid id PK
        uuid userId FK
        string type
        bool read }
    REFRESH_TOKEN { uuid id PK
        uuid userId FK
        string tokenHash
        bool used }
    ACCESS_AUDIT { bigint id PK
        uuid actorId
        string action }
    WORKSPACE_INVITE { string token PK
        uuid workspaceId FK
        string role }
    BOARD_MEMBER { uuid boardId FK
        uuid userId FK
        string role }
    BOARD_STAR { uuid boardId FK
        uuid userId FK }
    CARD_MEMBER { uuid cardId FK
        uuid userId FK }
    CARD_WATCHER { uuid cardId FK
        uuid userId FK }
    CARD_LABEL { uuid cardId FK
        uuid labelId FK }
    CUSTOM_FIELD_VALUE { uuid fieldId FK
        uuid cardId FK }
    ROLE_PERMISSION { int roleId FK
        int permissionId FK }
    USER_ROLE { uuid id PK
        uuid userId FK
        int roleId FK
        uuid tenantId }
```

**Standalone models** (no FK relations): `Setting` (PK `key`, key/value JSON config store) and `BackupRun` (backup history — see §11).

**Enums**: `Visibility` (`private|workspace|public`), `BoardRole` (`admin|member|observer` — see §8 for why it's unused in practice), `CustomFieldType` (`text|number|date|checkbox|dropdown`).

**Schema inconsistencies found**:
- `WorkspaceInvite.createdById` and `BackupRun.triggeredBy` are plain UUID columns referencing `User` conceptually, but **no Prisma relation/FK constraint is declared** for either.
- `(userId, roleId, tenantId)` uniqueness on `UserRole` is enforced only at the application layer — not as a DB constraint — per an in-schema comment, since `tenantId` is nullable.
- `Comment`/`Attachment`/`Activity` FKs to `Card`/`Board` cascade on delete, but `Activity.boardId`/`Activity.cardId` are both nullable, and `Reaction` is polymorphic (`cardId` XOR `commentId`) with no DB-level check constraint enforcing mutual exclusivity.

---

## 10. API Architecture

**Style**: REST over HTTP/JSON, no GraphQL/gRPC. Realtime updates via Socket.io (see §11). One webhook (Zalo).

**Versioning**: `> Not Found` — all routes are flat under `/api/*`, no `/api/v1` or content negotiation.

**Route structure**: plural resource nouns as top-level routers (`/api/boards`, `/api/cards`), nested sub-resources as path segments off a resource ID (`/api/cards/:id/comments`, `/api/boards/:id/members`) rather than independent collections. Several routers **re-export handlers from other modules directly** (`boards.routes.js` mounts `labels`/`customFields`/`cards` controllers; `cards.routes.js` mounts `customFields`/`comments`/`attachments` controllers) — a routing convenience that creates cross-router coupling (see §25).

**Public vs. authenticated**: two explicit fully-public routers (`landing`, `zalo`) plus one public sub-route (Google OAuth callback in `backup`). Every other router calls `.use(authenticate)`.

**Response envelope**: **not consistent**. Most success responses are the raw resource/array returned via `res.json(result)`; a few endpoints use `{ data, total, unreadCount }` or `{ count }` shapes. There is no top-level `{ success, data, error }` wrapper anywhere. Error responses *are* consistently shaped: `{ error: <CODE>, message: <string>, details?: {...} }` (see §16).

**Pagination/filtering/sorting**: **not uniform**. Offset pagination (`page`/`pageSize`, Zod-coerced query params) is used only by `admin` list endpoints and `notifications`; most list endpoints (cards, boards, lists) return the full result set ordered by a fixed field, with no `limit`/`offset`. Filtering is ad hoc via query params (e.g. `boardId`/`listId` on `GET /cards`).

**Health/observability endpoints live outside `/api`**: `GET /health` (checks DB + Redis) and `GET /metrics` (Prometheus text format) are mounted at the app root. **`/metrics` is confirmed unauthenticated and unrestricted** — no auth middleware, no IP allowlist in code (the infra layer relies on the port not being published externally; see §17).

---

## 11. Business Flow

### 11.1 Login → `/me`

```mermaid
sequenceDiagram
    actor U as User
    participant FE as Frontend (AuthProvider)
    participant API as API (auth)
    participant DB as PostgreSQL
    participant R as Redis

    U->>FE: submit email/password
    FE->>API: POST /api/auth/login
    API->>DB: find User by email
    API->>API: bcrypt.compare(password, hash)
    API->>DB: create RefreshToken (tokenHash, jti)
    API-->>FE: 200 { accessToken } + Set-Cookie refresh_token (httpOnly)
    FE->>FE: setAccessToken(accessToken) — in-memory only
    FE->>API: GET /api/me (Bearer accessToken)
    API->>R: check revoked_jti blacklist
    API->>DB: load user + roles
    API-->>FE: 200 user profile
```

### 11.2 Refresh rotation + reuse detection

```mermaid
sequenceDiagram
    participant FE as Frontend (axios interceptor)
    participant API as API (auth.service)
    participant DB as PostgreSQL
    participant R as Redis

    FE->>API: any request, expired Bearer token
    API-->>FE: 401
    FE->>API: POST /api/auth/renew (cookie: refresh_token)
    API->>DB: find RefreshToken by tokenHash
    alt token.used == true (reuse detected)
        API->>DB: delete ALL RefreshToken rows for user
        API->>DB: increment User.tokenVersion
        API->>R: invalidate perms cache
        API-->>FE: 401 REFRESH_REUSE (forces re-login everywhere)
    else valid & unused
        API->>DB: mark token used = true
        API->>DB: create new RefreshToken (rotation)
        API-->>FE: 200 { accessToken } + new Set-Cookie
        FE->>FE: retry original request once
    end
```

### 11.3 Card drag-and-drop → realtime sync across clients

```mermaid
sequenceDiagram
    actor U1 as User A (dnd-kit)
    participant FE1 as Frontend A (React Query)
    participant API as API (cards.service)
    participant DB as PostgreSQL
    participant WS as Socket.io
    participant FE2 as Frontend B (board:<id> room)

    U1->>FE1: drag card to new list/position
    FE1->>FE1: optimistic cache write (setQueryData)
    FE1->>API: PATCH /api/cards/:id/move
    API->>API: assertCardAccess (workspace role check)
    API->>DB: update Card.listId / position (transaction)
    API->>WS: emitToBoard(boardId, "card:moved", card)
    API-->>FE1: 200 card
    WS-->>FE2: card:moved event
    FE2->>FE2: invalidate ['board','lists','cards'] queries
    FE2->>API: refetch board/lists/cards
```

### 11.4 Scheduled backup → Google Drive

```mermaid
sequenceDiagram
    participant BQ as BullMQ (backup queue, cron)
    participant W as backup worker
    participant PG as pg_dump
    participant M as MinIO
    participant GD as Google Drive API
    participant DB as PostgreSQL (BackupRun)

    BQ->>W: job "scheduled-backup" (cron trigger, Asia/Ho_Chi_Minh)
    W->>DB: hasRunning()? then createRun("scheduled")
    W->>PG: spawn pg_dump --clean --if-exists --no-owner
    PG-->>W: stdout piped through zlib.gzip → db.sql.gz
    W->>M: list + download all objects
    W->>W: tar -czf uploads.tar.gz
    W->>DB: dump all Setting rows → configs.json
    W->>GD: ensureFolder(remoteFolder/stamp)
    W->>GD: upload db.sql.gz, uploads.tar.gz, configs.json
    W->>GD: applyRetention(keep = retentionCount)
    W->>DB: update BackupRun (status=success, sizeBytes, remotePath)
```

### 11.5 Zalo webhook → DeepSeek chatbot reply

```mermaid
sequenceDiagram
    participant Zalo as Zalo Platform
    participant API as API (zalo — public route)
    participant DS as DeepSeek API

    Zalo->>API: POST /api/zalo/webhook (update)
    API-->>Zalo: 200 { ok: true } (immediate ack)
    API->>API: setImmediate(handleUpdate)
    alt text starts with "/start"
        API->>Zalo: sendMessage(canned greeting)
    else has text
        API->>Zalo: sendChatAction("typing")
        API->>DS: POST /chat/completions (system prompt + question)
        DS-->>API: answer
        API->>Zalo: sendMessage(answer)
    end
```
> Note: the inbound webhook performs **no signature/secret verification** — see §17.

---

## 12. Dependency Graph

Module-level dependency graph (backend), derived from actual imports / cross-router mounting:

```mermaid
flowchart LR
    auth --> rbac
    users --> rbac
    workspaces --> rbac
    boards --> workspaces
    boards -.->|router re-export| labels
    boards -.->|router re-export| customFields
    boards -.->|router re-export| cards
    lists --> boards
    cards --> lists
    cards -.->|router re-export| customFields
    cards -.->|router re-export| comments
    cards -.->|router re-export| attachments
    comments --> cards
    checklists --> cards
    reactions --> cards
    reactions --> comments
    attachments --> cards
    notifications --> users
    admin --> rbac
    admin --> workspaces
    admin --> users
    admin --> backup
    admin --> landing
    backup --> queues[(queues/backup.queue)]
    zalo --> DeepSeek[(DeepSeek API)]
    zalo --> ZaloAPI[(Zalo Platform)]
    queues --> notifications
    realtime((realtime)) --> cards
    realtime --> lists
    realtime --> comments
    realtime --> reactions
    realtime --> customFields
    realtime --> attachments
    realtime --> notifications
```

Dashed edges mark the **router re-export coupling** flagged in §10/§25 (a module's router file directly imports and mounts another module's controller, rather than the caller depending on a stable interface).

**Frontend dependency**: `apps/user` and `apps/admin` both depend on `packages/ui` (source-aliased) for theming/auth/API-client/permission primitives, and both depend on the backend `api` service at runtime via a relative `/api` base URL (resolved by the Vite dev proxy in development, by the container's internal nginx in production). `apps/landing` depends on the backend only for `GET /api/landing` content, with a hardcoded fallback if that call fails.

---

## 13. External Services

| Service | Purpose | Integration |
|---|---|---|
| PostgreSQL | System of record | `@prisma/client` |
| Redis | JTI blacklist, permission cache (`perms:<userId>`, 300s TTL), BullMQ broker, backup-OAuth CSRF state, password-reset tokens | `ioredis` |
| MinIO (S3-compatible) | Attachments, avatars, workspace logos, board backgrounds, backup staging reads | `minio` npm client; presigned PUT/GET URLs signed against a browser-reachable client distinct from the internal Docker-network client |
| Google Drive API | Backup upload destination | `googleapis`, OAuth2 authorization-code flow (offline access, refresh token stored per backup settings) |
| SMTP | Transactional email (notifications, reminders) | `nodemailer`; falls back to a JSON transport (no real send) in dev when `SMTP_HOST` is unset |
| Zalo Bot API | Chatbot messaging | Raw `fetch`, no SDK; `bot-api.zaloplatforms.com` |
| DeepSeek API | LLM chat completions powering the Zalo bot | Raw `fetch`, no SDK; model `env.DEEPSEEK_MODEL` (default `deepseek-chat`) |
| Prometheus | Metrics scrape target for `/metrics` | pull-based, 15s interval |
| OTLP/Tempo | Distributed tracing | `@opentelemetry/exporter-trace-otlp-http`, HTTP export to `${OTEL_EXPORTER_OTLP_ENDPOINT}/v1/traces` |
| Telegram | Alertmanager notification channel | bot token + chat ID (placeholders in repo, filled on the VPS) |

---

## 14. Configuration

**Backend env** (`src/config/env.js`, single Zod schema — **startup fails fast** on any validation error): `NODE_ENV`, `PORT` (4000), `LOG_LEVEL`, `SERVICE_VERSION`, `OTEL_EXPORTER_OTLP_ENDPOINT`, `DATABASE_URL` (required), `REDIS_URL` (required), `JWT_SECRET` (required, no default), `COOKIE_SECURE` (default `false`), `ACCESS_TOKEN_TTL` (15m), `REFRESH_TOKEN_TTL_DAYS` (7), `MINIO_{ENDPOINT,PORT,ACCESS_KEY,SECRET_KEY,BUCKET,PUBLIC_URL}`, `SEED_ADMIN_{EMAIL,PASSWORD}`, `SEED_SUPER_ADMIN`, `APP_URL`, `SMTP_{HOST,PORT,SECURE,USER,PASS,FROM}`, `ENABLE_WORKERS`, `DEEPSEEK_{API_KEY,MODEL}`, `ZALO_{BOT_TOKEN,CHAT_ID,WEBHOOK_SECRET}`.

**Frontend config**: no build-time env override for the API base URL — both `apps/user` and `apps/admin` call `createApi('/api')` with a relative path, resolved by the Vite dev proxy (`http://localhost:4000`) in development and by the container's internal nginx in production. `apps/landing`'s Docker build accepts `NEXT_PUBLIC_USER_APP_URL`/`NEXT_PUBLIC_SITE_URL` build args (compose file defaults these to a specific dev VPS IP).

**Infra env files**: `.env.example` (runtime/DB/Redis/JWT/MinIO/`SEED_SUPER_ADMIN`), `.env.monitoring.example` (Grafana creds, OTel/log-level, Telegram bot token + chat ID; Postgres/Redis exporters reuse the base `.env`'s DB credentials).

**Docker/nginx config**: see §20.

---

## 15. Logging

**Backend**: `pino` (`src/observability/logger.js`) — JSON to stdout, `level` from `LOG_LEVEL` env, `base: { service, env, version }`, ISO timestamps, a `mixin()` that injects `trace_id`/`span_id` from the active OpenTelemetry span (correlating every log line to a trace), and a `redact` list (`req.headers.authorization`, `req.headers.cookie`, `password`, `token`, and wildcard variants) censored as `[redacted]`. No transport configured — shipped externally by Promtail → Loki. `pino-http` (`httpLogger.js`) auto-logs every request except `/metrics` and `/health`, with level escalation (`error` on 5xx, `warn` on 4xx).

**Known gap**: 27 `console.*` call sites across 16 files bypass the structured logger entirely — including the Zalo webhook handler and both queue-worker error handlers — losing trace-id correlation and redaction on those lines (see §25).

**Observability pipeline**: Grafana's Loki datasource has a `derivedFields` regex extracting `"trace_id":"(\w+)"` from log lines to deep-link into Tempo; Tempo's datasource back-links traces to Loki logs by `service.name`.

---

## 16. Error Handling

**`AppError`** (`src/lib/errors.js`): `{ status, code, message }`, with factory helpers `Unauthorized/Forbidden/BadRequest/NotFound/Conflict` used throughout services.

**Propagation**: services `throw` an `AppError` factory directly; controllers never catch — every route is wrapped by `ah()` (`Promise.resolve(fn(...)).catch(next)`), forwarding to Express's error chain.

**Global handler** (`errorHandler.js`, mounted last):
- `ZodError` → `400 { error: "VALIDATION_ERROR", message: "Invalid input", details: <fieldErrors> }`.
- `AppError` → `<err.status> { error: err.code, message: err.message }`.
- Anything else → logged as `Unhandled error`, `500 { error: "INTERNAL_ERROR", message: "Internal server error" }`.

**404 route handler**: `{ error: "NOT_FOUND", message: "Route not found" }`.

All three cases share one envelope shape — this is the one place the API *is* consistent (contrast §10).

**Deliberately swallowed errors** (best-effort side effects, never surfaced to the caller): `logAudit()`, `notify()`, `enqueueEmail()` — each catches and logs internally rather than failing the parent operation.

---

## 17. Security

| Concern | Status |
|---|---|
| Helmet | `> Not Found` — not a dependency, not imported anywhere. |
| Rate limiting | `> Not Found` — no `express-rate-limit` or custom throttling; login/refresh/password-reset are unprotected against brute force. |
| CORS | `cors({ origin: true, credentials: true })` — reflects any request `Origin` back while allowing cookies cross-origin. Permissive by default. |
| Input sanitization | `sanitizeBody` middleware trims/strips control characters from all `req.body` strings (skips password/token/secret/otp/code fields) — string hygiene only, not HTML/XSS sanitization. |
| SQL injection | Mitigated structurally — all data access goes through Prisma's parameterized query builder; the only raw query (`$queryRaw\`SELECT 1\``, health check) has no interpolation. |
| Password hashing | `bcryptjs`, cost factor 10. |
| Refresh-token security | Hashed at rest, httpOnly cookie, rotation + reuse detection (§7) — a genuinely strong pattern. |
| Cookie flags | `httpOnly` + `sameSite: strict` always; `secure` gated by `COOKIE_SECURE`, **defaulting to `false`** (intentional for plain-HTTP dev/IP deployments per an in-code comment — must be explicitly enabled for production HTTPS). |
| Attachment upload validation | **No server-side MIME/size allow-list.** Client self-reports `size`/`mime`; only string-length bounds are Zod-validated. Uploads go client→MinIO directly via a 5-minute presigned PUT, so the backend never inspects file bytes. |
| MinIO bucket policy | Bucket is provisioned with an explicit **public-read** policy (`s3:GetObject` for anonymous principals) — any object is fetchable by anyone with its key/URL, independent of the app-level presigned-GET flow. |
| Zalo webhook | **`ZALO_WEBHOOK_SECRET` is used only outbound** (registering the webhook with Zalo) — the inbound `/api/zalo/webhook` handler performs **no signature verification**, so it currently trusts any POST body unconditionally. |
| `/metrics` endpoint | Unauthenticated, unrestricted at the app level; relies entirely on the port not being published outside the Docker network in production. |
| Access token storage (frontend) | In-memory only, never `localStorage`/`sessionStorage` — a deliberately safe pattern against XSS token theft. |
| FE permission gating | Explicitly documented as UX-only; every mutation is re-checked server-side via `authorize()`. |
| TLS | Wildcard Cloudflare-origin cert for most subdomains; separate Let's Encrypt cert for `bot.` (DNS-only, bypasses Cloudflare). |

---

## 18. Performance

- **Caching**: Redis-backed permission cache (`perms:<userId>`, 300s TTL) avoids a multi-table join on every `authorize()` call; JTI blacklist entries auto-expire exactly at token `exp` rather than needing a cleanup job. React Query provides client-side cache + dedup on the frontend.
- **Fractional-index positioning** (`lib/position.js`, `STEP` constants both backend and frontend): list/card reordering computes a midpoint float between neighbors, avoiding an O(n) reindex of every sibling row on every drag — an intentional, well-applied technique.
- **Direct-to-storage uploads**: attachments/avatars/logos/backgrounds upload client→MinIO via presigned URLs, offloading file-transfer bandwidth from the API process entirely.
- **Streaming backup pipeline**: the DB dump streams `pg_dump`'s stdout directly through Node's `zlib.createGzip()` into the output file with no intermediate temp file.
- **Static asset caching**: each SPA's internal nginx sets 1-year immutable `Cache-Control` on `/assets/*` (hashed filenames) while forcing `no-store` on `index.html` — a correct SPA-cache-busting pattern.
- **Connection pooling**: Prisma Client is instantiated with no explicit pool-size override (`new PrismaClient()`), i.e. framework defaults apply — no PgBouncer or external pooler observed (see §19).
- **Pagination gap**: most list endpoints (cards, boards, lists) return the *entire* result set with no `limit`/`offset` — fine at current data volumes, but a latent performance cliff as boards/workspaces grow (see §25/§26).
- Nginx `gzip` compression on responses: `> Not Found` — no `gzip on;` directive observed in either the gateway or per-app nginx configs.

---

## 19. Scalability

At 10k / 100k / 1M-user scale, the current architecture has several concrete limits:

1. **In-memory Socket.io presence + rooms**: `onlineUsers` is a plain in-process `Map`, and Socket.io room membership is per-process. Running more than one `api` replica behind a load balancer would fragment both presence counts and room broadcasts (a client connected to replica A would never receive events emitted by replica B) — there is no `socket.io-redis-adapter` or equivalent in `package.json`. **Horizontal scaling of the API tier is not currently supported without this.**
2. **BullMQ workers run in-process**: `ENABLE_WORKERS` gates worker startup inside the same Node process that serves HTTP traffic; the compose file has only one `api` service, not a separate worker deployment. Under load, background jobs (email, reminders, backups) compete with request-handling for the same event loop/CPU.
3. **Single Postgres instance**: no read replica, no sharding, no PgBouncer/connection-pooler observed — all reads and writes hit one instance directly through Prisma's default pool.
4. **No declared horizontal scaling for `api`**: the compose file has no `deploy.replicas`, and this is plain Compose (not Swarm/k8s), so scaling out currently means manual re-architecture, not a config change.
5. **No rate limiting**: nothing in the API bounds request volume per client, so a traffic spike (organic or abusive) has no backpressure mechanism before it reaches Postgres/Redis.
6. **Full-array list endpoints** (see §18): as the number of cards per board grows, unpaginated endpoints will linearly increase response size and DB row-fetch cost.
7. **Redis has no persistence volume** (see §25): acceptable for cache/broker use today, but worth confirming intentional before relying on it for anything durable.

---

## 20. Deployment

**Topology**: one Docker Compose project (`name: trello`) per VPS — confirmed single-stack, no k8s/Swarm manifests anywhere in the repo. `make prod` currently runs the identical compose file as `make dev` (no `docker-compose.prod.yml` override exists yet — a documented placeholder).

```mermaid
flowchart TB
    subgraph net_frontend["network: frontend"]
        GW[gateway]
    end
    subgraph net_backend["network: backend"]
        GW
        FEUser[frontend-user]
        FEAdmin[frontend-admin]
        Landing[landing]
        API[api]
        PG[(postgres)]
        Redis[(redis)]
        MinIO[(minio)]
        CB[createbuckets]
        Prom[prometheus]
        AM[alertmanager]
        Graf["grafana\n127.0.0.1:3001"]
        NodeExp[node_exporter]
        PgExp[postgres_exporter]
        RedisExp[redis_exporter]
        Loki[loki]
        Promtail[promtail]
        Tempo[tempo]
    end
    GW --> FEUser
    GW --> FEAdmin
    GW --> Landing
    GW --> MinIO
    GW --> API
    GW --> Graf
    FEUser --> API
    FEAdmin --> API
    Landing --> API
    API --> PG
    API --> Redis
    API --> MinIO
    CB -->|bucket init| MinIO
    Prom --> API
    Prom --> NodeExp
    Prom --> PgExp
    Prom --> RedisExp
    Promtail --> Loki
    API -->|OTLP| Tempo
    Graf --> Prom
    Graf --> Loki
    Graf --> Tempo
    Prom --> AM
```

**Service ports** (base stack): `gateway` 80/443, `api` 4000, `minio` 9000 (S3) + 9001 (console), `frontend-user` 8080, `frontend-admin` 8081, `landing` 3000. `postgres`/`redis` publish no host ports. **Healthchecks**: `postgres` (`pg_isready`), `redis` (`redis-cli ping`), `minio` (`mc ready local`), `api` (`wget /health`); `api` and `createbuckets` `depends_on` their dependencies with `condition: service_healthy`.

**Volumes**: `pgdata` (Postgres data), `miniodata` (object storage); monitoring overlay adds `promdata` (15d retention), `amdata`, `grafanadata`, `lokidata` (7d retention), `tempodata` (7d retention). **Redis has no named volume — not persisted.**

**Edge gateway routing** (`nginx/gateway.conf`, behind Cloudflare):

| Subdomain | Target | Notes |
|---|---|---|
| `app.*` | `frontend-user:80` | main app |
| `admin.*` | `frontend-admin:80` | admin console |
| (root) | `landing:3000` | `default_server` |
| `media.*` | `minio:9000` | Host header preserved so presigned signatures match |
| `bot.*` | `api:4000/api/` | own Let's Encrypt cert, DNS-only (bypasses Cloudflare) |
| `internal.*` | `grafana:3000` | Prod-only observability access |

Each SPA also runs its own internal nginx (`apps/user/nginx.conf`, `apps/admin/nginx.conf` — byte-identical): proxies `/api/` and `/socket.io/` (with WS upgrade headers, 3600s read/send timeout) to `api:4000`, 1-year immutable caching on `/assets/`, `no-store` on `index.html`, SPA fallback to `index.html`.

**Makefile targets**: `dev` (`docker compose up -d --build`), `down`, `prod` (currently identical to `dev`), `migrate` (`prisma migrate deploy`), `seed`, `health` (curls all 4 app endpoints), `logs`.

**Certs**: a repo-root `certs/` directory exists but is **not referenced by any compose/nginx config** — confirmed unused/dead (see §25).

**Project deploy convention** (per this workspace's own `.claude/skills/deploy-workflow.md`, not backend/infra code but the team's documented process): local commit → tag `vX.Y.Z-rc.N` → deploy to Dev VPS → smoke test → tag `vX.Y.Z` (approval gate) → deploy to Prod VPS.

---

## 21. Testing

> Not Found. No `*.test.js`/`*.spec.js` files exist in any of the three repos (excluding `node_modules`), no `jest.config.*`/`vitest.config.*`, and no `test` script in any `package.json`. There is zero automated test coverage (unit, integration, or E2E) as of this document.

---

## 22. Coding Convention

**Backend**: every module follows `<name>.routes.js → <name>.controller.js → <name>.service.js (→ <name>.schema.js)`; routers are named exports (`export const xRouter = Router()`), controllers/services use namespace imports (`import * as c from "./x.controller.js"`); CRUD verbs (`list*/create*/get*/update*/delete*`) name service functions, while controllers use short generic names (`list/create/get/update/remove`) since the module prefix supplies context; delete/void endpoints consistently return `204 No Content`; nearly every service function's first statement is an `assert*Access(...)` guard call; comments are sparse, single-line, and mixed Vietnamese/English.

**Frontend**: components are PascalCase files matching their export; hooks are `use`-prefixed and colocated by domain in `lib/*.js`; mutation hooks consistently follow `use<Verb><Noun>(scopeId)` returning a `useMutation` with toast + cache-invalidate. **Inconsistency observed**: `apps/user` page components use bare names (`BoardView`), while `apps/admin` uses a `*Page` suffix (`RolesPage`, `UsersPage`) — the two apps drifted on this convention.

**Database naming**: snake_case tables/columns via Prisma `@map`/`@@map` (matches this workspace's own `.claude/rules/naming-conventions.md`).

---

## 23. Design Pattern

Detected, with evidence:

| Pattern | Where |
|---|---|
| Layered architecture | `routes → controller → service → prisma` in every backend module. |
| Singleton | Module-level `prisma`, `redis`, `minio`/`minioPublic`, BullMQ `queueConnection`, and the Socket.io `io` instance are each created once and imported everywhere. |
| Guard/assertion (hand-rolled ACL resolution) | `assertWorkspaceAccess`/`assertBoardAccess`/`assertCardAccess` — plain functions called at the top of service methods, not Express middleware or a policy object. |
| Decorator | `ah()` wraps every async route handler for uniform error forwarding. |
| Factory | `Unauthorized()/Forbidden()/BadRequest()/NotFound()/Conflict()` build configured `AppError` instances. |
| Observer / pub-sub | `emitToBoard`/`emitToUser` push mutation events over Socket.io rooms. |
| Producer/consumer | BullMQ `Queue`/`Worker` pairs for email, reminders, backup. |
| Provider (frontend) | React Context providers for Auth/Theme/Toast/Confirm, composed once at the app root. |
| Optimistic UI | React Query `onMutate`/`onError`/`onSettled` triad used for card/list moves and board-star toggles. |

**Not detected** (confirmed by search, not present): Repository/DAO pattern (Prisma Client is the only data-access abstraction — no repository layer wraps it), Dependency Injection container (plain ES-module imports), CQRS, Domain-Driven Design layering, Hexagonal/Clean Architecture, Event Sourcing.

---

## 24. Strengths

- Clear, consistent feature-slicing on both backend (`modules/<name>/{routes,controller,service,schema}.js`) and frontend (domain-grouped React Query hooks), which keeps most single-feature changes localized.
- The auth design is genuinely strong for its class: hashed-at-rest rotating refresh tokens with reuse detection, a `tokenVersion` kill-switch, and an auto-expiring Redis JTI blacklist — this is a more complete implementation than many production apps ship.
- Optimistic-update + Socket.io-invalidate is applied consistently for drag-and-drop and card mutations, giving multi-client convergence without a heavier CRDT/OT system.
- The observability stack (RED metrics + SLO burn-rate alerting + logs + traces, correlated via `trace_id`) is unusually complete for a project this size, and is wired end-to-end (Prometheus scrape → Grafana; Loki↔Tempo cross-linking; Alertmanager → Telegram).
- Shared `packages/ui` design-token/theming package keeps two independently-deployed React apps (`user`, `admin`) visually and behaviorally consistent without duplicating the auth/API-client/permission logic.
- Presigned-URL direct-to-storage uploads and fractional-index positioning are both deliberate, correctly-applied performance techniques rather than defaults.

---

## 25. Technical Debt

- **God files**: `admin.service.js` (875 lines — the largest file in the backend by a wide margin) mixes stats, user management, RBAC admin, workspace admin, storage cleanup, system health/config, audit, and landing-content editing in one module. `CardModal.jsx` (881 lines) and `BoardView.jsx` (862 lines) on the frontend each carry 15–30 local `useState` calls and multiple unrelated sub-features in one file.
- **`console.*` bypassing the structured logger**: 27 occurrences across 16 backend files (including the Zalo webhook handler and queue-worker error handlers) skip trace-id correlation and redaction entirely.
- **Duplicated authorization-chain logic**: the "walk card→list→board→workspace, then assert access" pattern is re-implemented with slightly different Prisma `select` shapes in `comments.service.js` and `checklists.service.js` instead of reusing `cards.service.js`'s `assertCardAccess`.
- **Inconsistent pagination** across list endpoints (§10/§18).
- **Router re-export coupling**: `boards`/`cards` routers directly import and mount other modules' controllers (§10/§12) rather than depending on a stable interface — fragile as the module count grows.
- **`BoardMember.role` is schema/API surface with no behavioral effect** — it exists and is settable via the API but is never consulted by any authorization check (§8), which is actively misleading to anyone reading the schema.
- **Missing FK relations**: `WorkspaceInvite.createdById`, `BackupRun.triggeredBy` (§9).
- **Dead config**: repo-root `certs/` directory is not wired into any compose/nginx config (§20).
- **Zero automated tests, zero CI/CD** (§21).
- **`make prod` is a placeholder identical to `make dev`** — no production-specific hardening (resource limits, replica count, restart policy tuning) is currently expressed anywhere.
- **Redis has no persistence volume** — acceptable for a pure cache/broker role, but should be a deliberate decision, not an oversight.
- **No signature verification on the Zalo webhook** (§17) — currently trusts any POST body.
- **No server-side attachment validation** and a **public-read MinIO bucket policy** (§17).
- **Horizontal-scale blockers**: in-memory Socket.io presence/rooms and in-process BullMQ workers (§19).
- Magic numbers duplicated instead of shared (e.g. `BCRYPT_ROUNDS = 10` hardcoded identically in two files).

---

## 26. Improvement Proposal

**High priority**
1. Add `helmet` and rate limiting (especially on `/auth/*`) — currently zero brute-force protection on login/refresh/password-reset.
2. Verify the Zalo webhook signature/secret on inbound requests — it is currently fully open.
3. Stand up automated tests (unit + integration) and a CI pipeline — there is no safety net for any change today.
4. Give `make prod` a real production compose override instead of reusing the dev config verbatim.
5. Decide and document Redis persistence intentionally (enable AOF/RDB, or explicitly accept cache/queue loss on restart).

**Medium priority**
6. Split `admin.service.js` by sub-domain (`admin.users`, `admin.rbac`, `admin.workspaces`, `admin.system`); split `CardModal.jsx`/`BoardView.jsx` into focused sub-components.
7. Centralize the card/comment/checklist → workspace access-resolution chain into one reusable helper.
8. Standardize pagination (`page`/`pageSize`) across all list endpoints, not just `admin`/`notifications`.
9. Add a Socket.io Redis adapter and move presence tracking to Redis before attempting to run more than one `api` replica.
10. Enforce a server-side MIME/size allow-list for uploads and move the MinIO bucket off public-read in favor of signed access only.

**Low priority**
11. Replace remaining `console.*` calls with the existing `pino` logger for full trace correlation.
12. Introduce `/api/v1` versioning before the API gains external/third-party consumers.
13. Resolve the `BoardMember.role` inconsistency — either wire it into authorization or remove it from the schema/API to avoid misleading future readers.
14. Add declared Prisma relations for `WorkspaceInvite.createdById` and `BackupRun.triggeredBy`.
15. Remove or wire in the unused root `certs/` directory.

---

## 27. Appendix

All diagrams in this document, indexed for quick reference:

- **System / component diagram** — §4 System Architecture.
- **Deployment / Docker network diagram** — §20 Deployment.
- **Entity-Relationship diagram** (full schema) — §9 Database.
- **Sequence diagrams**:
  - Login → `/me` — §11.1
  - Refresh-token rotation + reuse detection — §11.2
  - Card drag-and-drop realtime sync — §11.3
  - Scheduled backup → Google Drive — §11.4
  - Zalo webhook → DeepSeek chatbot — §11.5
- **Module dependency graph** — §12 Dependency Graph.
