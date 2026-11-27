# Deploy Workflow — Local → Dev → Prod

> "Code that doesn't run on Dev doesn't go to Prod."

> 🚫 **PROD DEPLOY POLICY (applies to all projects):**
> - All new feature development and testing happens on **Dev VPS only**.
> - **Production deploys are PROHIBITED** unless the owner explicitly types **"I agree to deploy to production"** in the current prompt.
> - Even after that phrase, Claude must confirm once more before executing any prod deploy.
> - Claude must **STOP after tagging `vX.Y.Z-rc.N`** and building on dev — never self-promote rc → stable. Wait for explicit owner confirmation before creating the stable tag.

Two separate environments: **Dev VPS** for smoke testing → confirm OK → **Prod VPS** goes live. For multi-app port rules, see [`multi-app-infra.md`](multi-app-infra.md).

---

## Flow Overview

```
LOCAL                   GITHUB              DEV VPS               PROD VPS
──────                  ──────              ───────               ────────
git commit
git tag vX.Y.Z-rc.N ──► push tag ──────► git checkout rc.N
                                           make dev
                                           smoke test
                                                │
                                           ✋ Approve
git tag vX.Y.Z ─────────────────────────────────────────────►  git checkout vX.Y.Z
git push tag                                                     make prod
                                                                 make health
```

---

## Phase 1 — Local: Commit + Tag Release Candidate

```bash
git status
git add -p
git commit -m "feat: short summary"

git tag v1.3.0-rc.1        # rc = release candidate, deploys to Dev
git push origin main
git push origin v1.3.0-rc.1
```

**Tag convention:**

| Tag | Target | Meaning |
|-----|--------|---------|
| `v1.3.0-rc.1` | Dev VPS | Release candidate — under test |
| `v1.3.0` | Prod VPS | Stable — approved for production |

---

## Phase 2 — Dev VPS: Smoke Test

```bash
ssh my-vps-dev
cd /opt/<app>/<infra-folder>
git pull --tags
git checkout v1.3.0-rc.1

make dev       # docker compose up
make health    # smoke test
```

**Verification checklist:**
- [ ] DB migrations ran without error
- [ ] `GET /health` → `{"status":"ok"}`
- [ ] Login / logout flow works
- [ ] New feature behaves per spec
- [ ] No regression on existing features

> Dev data: seed/fake only. Never use production data on Dev.

---

## Phase 3 — Gate: Approve to Promote

After Dev QA passes, create the stable tag from the same commit:

```bash
# On local machine
git checkout v1.3.0-rc.1
git tag v1.3.0              # stable — no -rc suffix
git push origin v1.3.0
```

This tag is the manual approval gate. No stable tag = no prod deploy.

---

## Phase 4 — Prod VPS: Deploy Live

```bash
ssh my-vps-prod
cd /opt/<app>/<infra-folder>
git pull --tags
git checkout v1.3.0

make prod      # pull images + migrate DB + restart containers
make health    # verify {"status":"ok"}
```

**What `make prod` does:**
1. `docker compose pull` — pull new images
2. `docker compose run migrate` — run pending DB migrations
3. `docker compose up -d` — restart api + nginx (zero-downtime where possible)

---

## Dev vs Prod Comparison

| Aspect | Dev VPS | Prod VPS |
|--------|---------|----------|
| Purpose | Test rc tags, QA, smoke test | Serve real users |
| Tag | `v1.3.0-rc.N` | `v1.3.0` (stable only) |
| Data | Seed / fake data | Real data with backups |
| Domain | ask owner (Dev VPS IP) | ask owner (Prod domain) |
| TLS | None (HTTP only) | Let's Encrypt via Cloudflare |
| Log level | `debug` | `info` |
| Backups | Not required | Daily, off-site |

---

## Step Summary

| Step | Where | Command | Purpose |
|------|-------|---------|---------|
| 1. Commit | Local | `git commit` | Save changes |
| 2. Tag rc | Local | `git tag v1.3.0-rc.1` | Mark release candidate |
| 3. Push | Local | `git push origin main --tags` | Upload to GitHub |
| 4. Deploy Dev | Dev VPS | `make dev` | Start test environment |
| 5. QA | Dev VPS | Manual + `make health` | Verify correctness |
| 6. Approve | Local | `git tag v1.3.0` | Gate — approve for prod |
| 7. Deploy Prod | Prod VPS | `make prod` | Ship to users |
| 8. Verify | Prod VPS | `make health` | Confirm healthy |

---

## Alternate Workflow — Dev VPS → Prod VPS (No Local Machine)

> Use this workflow when all development and testing happens directly on the Dev VPS. Local machine is not involved at any step.

```
DEV VPS                         GITHUB                  PROD VPS
───────                         ──────                  ────────
git commit + push
git tag vX.Y.Z-rc.N ──────────► rc tag on GitHub
docker compose build + up
smoke test
     │
     ✋ GATE: rc tag MUST exist before owner can approve
     │
Owner approves
     │
git tag vX.Y.Z ────────────────► stable tag on GitHub ──► git fetch --tags
                                                           git checkout vX.Y.Z
                                                           docker compose build + up
                                                           health check ✅
```

> **Hard rule:** A stable tag (`vX.Y.Z`) MUST be created from the rc commit before any prod deploy starts. Deploying directly from `main` HEAD or an untagged commit is not allowed.

### Step-by-Step

**Phase 1 — Develop & test on Dev VPS**

```bash
ssh my-vps-dev
cd /opt/<app>/<repo>   # backend or frontend repo

# Commit and push
git add -p
git commit -m "fix: short description"
git push origin main

# ⚠️ MANDATORY: tag as release candidate BEFORE building
git tag vX.Y.Z-rc.1
git push origin vX.Y.Z-rc.1

# Build only the changed service (never force-recreate DB/Redis)
cd /opt/<app>/<infra-folder>
docker compose build --no-cache api        # or: web, admin
docker compose up -d --no-deps api

# Verify
docker compose exec api wget -qO- http://localhost:8080/health
docker compose logs api --tail 20
```

**Phase 2 — Owner approves (gate)**

1. Owner tests on Dev VPS URL
2. Owner gives explicit approval: **"I agree to deploy to production"**
3. **No approval = no prod deploy. No exceptions.**
4. If issues found → fix, bump rc (`-rc.2`, `-rc.3`), re-test. Never skip to prod.

**Phase 3 — Create stable tag (MANDATORY before prod deploy)**

```bash
# On Dev VPS — same commit as the approved rc, no new code
cd /opt/<app>/<backend-repo>
git tag vX.Y.Z          # ← MUST be done before touching prod
git push origin vX.Y.Z

cd /opt/<app>/<frontend-repo>
git tag vX.Y.Z
git push origin vX.Y.Z
```

> ⚠️ If the stable tag does not exist on GitHub, do NOT proceed to Phase 4.

**Phase 4 — Deploy to Prod VPS**

```bash
ssh my-vps-prod
cd /opt/<app>/<backend-repo>
git fetch --tags --force
git checkout vX.Y.Z     # ← checkout the stable tag, never main HEAD

cd /opt/<app>/<frontend-repo>
git fetch --tags --force
git checkout vX.Y.Z

# Build + restart (only changed services, never touch DB/Redis)
cd /opt/<app>/<infra-folder>
docker compose -f docker-compose.yml -f docker-compose.prod.yml build --no-cache api web
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --no-deps api web

# Health check — must pass before declaring success
docker compose exec api wget -qO- http://localhost:8080/health
```

**Phase 5 — Rollback (if prod breaks)**

```bash
ssh my-vps-prod
cd /opt/<app>/<backend-repo> && git checkout vX.(Y-1).Z
cd /opt/<app>/<frontend-repo> && git checkout vX.(Y-1).Z
cd /opt/<app>/<infra-folder>
docker compose -f docker-compose.yml -f docker-compose.prod.yml build --no-cache api web
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --no-deps api web
```

### Critical Rules

| Rule | Detail |
|---|---|
| **RC tag before build** | Tag `vX.Y.Z-rc.N` on dev BEFORE building the image — not after |
| **Stable tag before prod** | Tag `vX.Y.Z` MUST exist on GitHub before any prod deploy starts |
| **Never checkout main on prod** | Always `git checkout vX.Y.Z` — never `git checkout main` or no-tag HEAD |
| **Never `--force-recreate` on prod** | Only use `--no-deps <service>` — never recreate DB or Redis |
| **Always `-f docker-compose.prod.yml`** | Base compose uses named volumes; prod compose uses host paths |
| **No prod deploy without owner approval** | Wait for explicit approval after rc testing |
| **Tag both repos together** | Backend + Frontend must be tagged at the same version |
| **AI must STOP after rc tag** | After tagging `vX.Y.Z-rc.N` and building on dev, Claude MUST stop and say: "Tagged rc, build finished on dev. Once you test OK, I'll tag stable." — never self-promote rc → stable without explicit owner confirmation |

---

## Feature Freeze & Version Tagging

> Use semantic versioning to mark stable prod baselines. New feature work always flows through dev first — prod only receives tagged, approved versions.

### Rules

| Rule | Detail |
|------|--------|
| `main` branch | Always reflects latest dev work — may be unstable |
| Version tag (`v1.0.0`) | Marks a stable, prod-approved commit |
| Prod only runs tagged versions | Never deploy raw `main` HEAD to prod without a tag |
| One tag per release | Tag both backend and frontend repos at the same time |

### Tag convention

| Tag | Meaning | When to use |
|-----|---------|-------------|
| `v1.0.0` | Major stable release | First production deployment or breaking change |
| `v1.1.0` | New feature added | New feature tested on dev, approved for prod |
| `v1.1.1` | Bug fix on existing release | Hotfix to prod without new features |

### Workflow

```
1. Develop + test on Dev VPS
2. Commit + push to main (GitHub)
3. When ready to ship → tag both repos:

   git tag v1.1.0
   git push origin v1.1.0

4. Deploy tagged version to prod:

   ssh my-vps-prod
   git pull --tags
   git checkout v1.1.0
   docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build

5. Verify prod is healthy
6. If prod breaks → roll back to previous tag:

   git checkout v1.0.0
   docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

### Current prod baseline

| Repo | Stable tag | Commit |
|------|-----------|--------|
| `<backend-repo>` | `vX.Y.Z` | — |
| `<frontend-repo>` | `vX.Y.Z` | — |

> Update this table each time a new version is tagged and deployed to prod.

---

## ⚠️ DB Migration Warning — Manual Step Required on Prod

`docker-entrypoint-initdb.d` only runs SQL files when the PostgreSQL volume is **first created** (empty data directory). It does **NOT** re-run when new migration files are added to an already-initialized database.

**Rule: every new migration file must be manually applied to the prod database.**

```bash
# Check current table structure
ssh my-vps-prod "docker exec -i <db-container> psql -U <db-user> -d <db-name> -c '\d <table>'"

# Apply the migration manually
ssh my-vps-prod "docker exec -i <db-container> psql -U <db-user> -d <db-name>" < ./migrations/<NNN>_name.sql
```

### Migration tracking table (add one per project)

Keep a table like this in the project's deploy doc or `.claude/references/` to track which migrations have been applied to prod:

| Migration file | Applied to prod | Notes |
|---|---|---|
| `001_init.sql` | ✅ Auto (DB first init) | Base schema |
| `002_feature.sql` | ✅ Manual (YYYY-MM-DD) | Description of change |
| `003_next.sql` | ⬜ Pending | Apply before next deploy |

> When adding a new migration: update this table, apply manually to prod, then deploy the new backend build.
