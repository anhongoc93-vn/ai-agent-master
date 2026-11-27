# VPS → VPS k3s Migration Playbook

> Generic, repeatable recipe for moving a single-node k3s cluster (dev or prod) from one VPS to
> another — expiring term, provider swap, resize, whatever the trigger. Derived from two real
> migrations on this repo: prod (`203.0.113.10` → `203.0.113.20`, see
> `.claude/plans/VPS_PROD_MIGRATION_SPEC.md`) and dev (`203.0.113.30` → `203.0.113.40`, see
> `.claude/plans/VPS_DEV_MIGRATION_SPEC.md`). Read this before starting a third one — it's the
> "how"; `lesson-learned-danny.md` has the broader "why" behind related incidents.
>
> Placeholders: `<OLD_IP>`, `<NEW_IP>`, `<SSH_ALIAS>` (e.g. `asset-vps-dev`), `<NAMESPACE>` (e.g.
> `tai-san-viet-dev`), `<APP>` (e.g. `tai-san-viet`).

---

## Workflow overview

```mermaid
flowchart TD
    A["0. Write a spec\n(.claude/plans/VPS_&lt;ENV&gt;_MIGRATION_SPEC.md)\nget explicit go-ahead"] --> B["1. Pre-flight audit on OLD VPS\nlive kubectl, every namespace's Ingress,\nPV paths, Secret names, disk usage"]
    B --> C["2. Provision NEW VPS\nuser + sudo + SSH key"]
    C --> D["3. Identify OS\n(CentOS vs Ubuntu)"]
    D --> E["4. Install k3s\nversion-matched, default bind-address"]
    E --> F{"CentOS?"}
    F -->|yes| G["5. Fix secure_path,\ninstall docker/rsync/git/helm"]
    F -->|no| H
    G --> H["6. Recreate hostPath dirs\ncorrect uid:gid ownership"]
    H --> I["7. Apply namespaces + PV/PVC\n(empty, correctly-owned)"]
    I --> J["8. Sync data VPS-to-VPS\ndirect rsync, no Mac relay"]
    J --> K["9. Apply Secrets\nserver-to-server pipe only"]
    K --> L["10. Apply workload manifests\nDeployments/StatefulSets/Ingress"]
    L --> M["11. Verify app via real Ingress path\n(Host header curl, not just pod-local)"]
    M --> N["12. Repoint CI/CD\ngrep old IP repo-wide, commit+push"]
    N --> O["13. Repoint other DNS\n(Cloudflare A records, admin tools)"]
    O --> P["14. Repoint local SSH config\n+ update docs with old IP"]
    P --> Q["15. Verify a REAL CI/CD trigger\nfires against new host"]
    Q --> R["16. Grep secrets for\nhardcoded public IPs"]
    R --> S["17. Kill/restart local tunnels\npointed at old IP"]
    S --> T{"New VPS fully verified?"}
    T -->|no| U["STOP — do not touch old VPS\nfix and re-verify"]
    U --> M
    T -->|yes| V["18. Scale OLD VPS workloads to 0\n(never delete) — rollback safety net"]

    style A fill:#1f6feb,color:#fff
    style T fill:#d29922,color:#000
    style U fill:#da3633,color:#fff
    style V fill:#238636,color:#fff
```

**Reading this diagram**: steps 1–10 build the new cluster, 11 is the first real checkpoint,
12–17 repoint everything *pointing at* the old IP (CI/CD, DNS, local tooling, docs), and 18 is the
only step that touches the old VPS — deliberately last, deliberately non-destructive (scale to 0,
not delete).

### Step-type breakdown

| Phase | Steps | Reversible? | Where mistakes actually happened (both real migrations) |
|---|---|---|---|
| Spec + audit | 0–1 | Yes (read-only) | Missed namespace (Headlamp) not in original spec draft — caught only by auditing *every* namespace's Ingress, not just the app's |
| Build new cluster | 2–6 | Yes (new box, nothing live yet) | `--bind-address 127.0.0.1` copied from old install history without understanding it → whole cluster stuck `CrashLoopBackOff` |
| Data + secrets | 7–9 | Risky (writes to new box only, old box untouched) | uid/gid rewritten to local-machine user when relaying rsync through a Mac; stale `local-path` PVC annotations broke provisioning |
| App verification | 10–11 | Yes (new box still not receiving real traffic yet) | — |
| Repoint the world | 12–17 | **Hard to reverse** — old IP references removed from CI/CD, DNS, SSH config | Jenkins SSH key append silently didn't land (tool-permission classifier blocked it, went unverified); `MINIO_PUBLIC_URL` secret value still had the old IP baked in — broke images in production use days after "done" |
| Decommission | 18 | **No** (once old VPS's term actually expires) | Old dev VPS had a 1-day expiry — no multi-day rollback window like prod had; budget verification time *before* this step accordingly |

---

## Before touching anything — write a spec first

Per `write-guard.md` / this repo's plan-review policy: produce a spec doc under `.claude/plans/`
(`VPS_<ENV>_MIGRATION_SPEC.md`) covering the sections below, and get an explicit go-ahead before
executing. A migration is exactly the kind of broad, hard-to-reverse operation that policy exists
for — SSH/firewall changes, data moves, DNS cutovers, CI/CD repoints.

Sections to fill in the spec (see the two real specs above for worked examples):
- **Why** — what's forcing this (expiry, resize, provider swap) and the deadline if any.
- **Source (old VPS) — current known state** — pull this from a **live audit**, not repo greps
  alone: `kubectl get all -A -o wide`, exact k3s version, PV hostPaths + sizes, all Secret names
  (not values), all Ingress hosts, anything with real public DNS vs. fake `.local` hostnames.
- **Target (new VPS) — desired end state**.
- **Migration order** (see below).
- **Rollback** — is there a safety window (old box left running, scaled to 0) or is this a
  one-shot (old box's term ends imminently, no grace period)? State this explicitly — it changes
  how much care to budget on verification before touching the old box.
- **Boundaries** — Always do / Ask first / Never do.

---

## Pre-flight audit — don't trust the repo's own docs

Repo docs (including this playbook and past specs) go stale. Always re-verify live:

```bash
ssh <old-alias> "sudo k3s kubectl version"
ssh <old-alias> "sudo k3s kubectl get pods -A -o wide"
ssh <old-alias> "sudo k3s kubectl get pv,pvc -A"
ssh <old-alias> "sudo k3s kubectl get secrets -n <NAMESPACE>"
ssh <old-alias> "sudo k3s kubectl get ingress -A -o wide"          # catch every namespace, not just the app's
ssh <old-alias> "sudo k3s kubectl get pv <pv-name> -o jsonpath='{.spec.hostPath.path}'"
ssh <old-alias> "sudo du -sh /opt/<APP>/data/*"
ssh <old-alias> "free -h; df -h /; nproc"
```

**Check every namespace's Ingress, not just the app's own.** Both real migrations here found an
internal admin tool (Headlamp) running in its own namespace with **real Cloudflare DNS + Origin CA
TLS**, invisible if you only inspect the app's namespace — the app's own Ingress used fake
`.local` hostnames with no DNS, which made it easy to assume "no DNS work needed" until the
Headlamp Ingress turned up.

---

## Migration order

1. **Provision the new VPS**: create the deploy user, sudo (NOPASSWD via `wheel` +
   `/etc/sudoers.d/<user>`), append the SSH public key, confirm `sudo whoami` works over the new
   key before doing anything else.
2. **Identify the OS** — `cat /etc/os-release`, don't trust a hosting panel's OS icon. CentOS vs.
   Ubuntu changes several steps below.
3. **Install k3s**, version-matched to the old cluster (`INSTALL_K3S_VERSION=...`). **Do not**
   blindly copy old `INSTALL_K3S_EXEC` flags from history/docs without understanding them — see
   the bind-address gotcha below, hit on the *second* migration despite the first one working fine
   with different flags.
4. **CentOS-specific fixes** (skip on Ubuntu — its defaults already handle these):
   - `secure_path` in `/etc/sudoers` excludes `/usr/local/bin`, where `k3s`/`kubectl`/`crictl`/`ctr`
     actually live → `sudo k3s kubectl` fails with `command not found`. Fix: symlink each into
     `/usr/bin` (`ln -sf /usr/local/bin/k3s /usr/bin/k3s`, same for the others) rather than editing
     `secure_path` — matches what the installer already did for the equivalent Ubuntu path.
   - Docker not preinstalled — needed if any deploy pipeline does `docker build` on the VPS itself
     (distinct from k3s's own containerd, which handles cluster image pulls). Install via the
     official `docker-ce` CentOS repo, enable + start, add the deploy user to the `docker` group.
   - `rsync`, `git`, `helm` — none of these ship on a bare CentOS Stream box either. Install as
     needed, don't assume.
5. **Recreate hostPath directories with correct ownership** *before* applying any PV/PVC:
   - Inspect the source data's actual uid/gid first (`sudo stat -c '%u:%g' /opt/<APP>/data/postgres`
     etc.) — don't assume standard images' uids match; verify per workload.
   - `mkdir -p` the target dirs, `chown <uid>:<gid>`, matching what was found.
6. **Apply namespaces + PV/PVC manifests** (empty, correctly-owned dirs) before any workload that
   mounts them.
7. **Sync data VPS-to-VPS directly** — never relay through a local machine if avoidable:
   - Generate a fresh SSH keypair on the **new** VPS, append its public key to the **old** VPS's
     `authorized_keys`. This sidesteps the local-machine uid/gid-rewrite trap entirely (a Mac/local
     relay silently rewrites file ownership to the local user during `rsync`, which then requires a
     `chown -R` fixup pass afterward and is easy to forget on one directory).
   - Target dirs are usually root-owned/`700` (e.g. postgres data) — the invoking user can't write
     into them without either running rsync as root (breaks SSH key lookup unless root's own
     `~/.ssh` has the key) or temporarily opening permissions. The pattern that works: `chmod 777`
     (or `711` on the parent, for directory traversal) as the unprivileged deploy user, run rsync as
     that same user, **then** `chown -R <uid>:<gid>` and restore original perms. Chown-after, not
     chown-before — an unprivileged rsync process can't itself set arbitrary ownership.
   - For a **dynamic** `local-path`-provisioned PVC (not a manually-created hostPath PV): apply the
     bare PVC spec from the repo (no stale `pv.kubernetes.io/*` binding annotations, no
     `volumeName`) so the provisioner creates a **fresh** PV/directory on the new node first; only
     then rsync data into that fresh directory. Applying an old cluster's *exported* PVC YAML
     verbatim carries stale `volume.kubernetes.io/selected-node: <old-node-name>` annotations that
     break provisioning on the new cluster (`ClaimLost` / node-not-found).
8. **Apply Secrets by piping directly between the two servers**, never landing plaintext on a local
   disk or in your own context:
   ```bash
   ssh <new-alias> "ssh <old-alias> 'sudo k3s kubectl get secret <names> -n <ns> -o yaml' | sudo k3s kubectl apply -f -"
   ```
   Same pattern for any per-repo GitHub deploy key needed to `git clone` the app repo onto the new
   VPS for local build/dev workflows.
9. **Apply the remaining workload manifests** (Deployments/StatefulSets/Services/CronJobs/Ingress),
   verify every pod reaches `Running`/`Ready` — expect a couple of early restarts if a dependent
   pod (e.g. postgres) is still warming up; that's normal, not a failure.
10. **Verify the app responds** through the real ingress path (not just `kubectl exec ... curl
    localhost`), e.g. `curl -H "Host: <ingress-host>" http://<new-ip>/health`.
11. **Repoint CI/CD** (Jenkins/GitHub Actions) — grep the whole repo for the old IP, not just the
    obvious deploy pipeline:
    ```bash
    grep -rn "<OLD_IP>" --include="*" . | grep -v .git/
    ```
    Edit every hit that's a functional host reference (env vars like `PROD_HOST`/`DEV_HOST`), leave
    purely descriptive comment mentions alone if they don't affect behavior. Append the CI system's
    own SSH key to the new VPS's `authorized_keys`. Commit + push to the branch the pipeline is
    configured to build from — **editing pipeline behavior only in the CI UI doesn't survive** an
    SCM-driven job's next fetch; the Jenkinsfile in the repo is the actual source of truth.
12. **Repoint any other DNS records found in step "pre-flight"** (Cloudflare A records, admin tool
    subdomains) — reuse existing Origin CA certs where the SAN already covers the subdomain, no
    need to reissue.
13. **Repoint local SSH config**: update `~/.ssh/config` (decide once, up front, whether to
    repoint the existing alias to the new IP — keeps every doc/script/QA tunnel that references the
    alias name working unchanged — or add a new alias, which requires touching every reference).
    `ssh-keygen -R <old-ip>` if reusing the alias name, to avoid a host-key mismatch warning; expect
    to need `-o StrictHostKeyChecking=accept-new` again for any *direct-IP* SSH to the old box
    afterward, since removing the old IP's known_hosts entry affects direct-IP access too, not just
    the alias.
14. **Update docs that hardcode the old IP** — `grep -rn "<OLD_IP>"` across `.claude/references/`
    and `.claude/skills/`, not just the app repo's own config.
15. **Verify a real CI/CD trigger fires against the new host** before calling this done — manual
    SSH verification is not enough. Both real migrations here found gaps (a Jenkins SSH key append
    that silently didn't land, a missing directory with the wrong parent ownership) that only
    surfaced on the *first real pipeline run* post-migration, invisible to `curl`-based app checks.
16. **Grep secrets for hardcoded IPs, not just hostnames** — see the dedicated gotcha below. This
    is easy to miss because in-cluster traffic (which most verification checks exercise) uses
    internal DNS names that survive a migration for free; it's specifically **secret values meant
    to be embedded in API responses for a browser to hit directly** (e.g. a public object-storage
    URL) that carry a raw IP and silently break.
17. **Kill and restart any local dev tooling** pointed at the old IP — SSH tunnels, `hostproxy.py`-
    style local proxies, anything a QA/dev workflow left running. `pgrep -fl <script-name>` to find
    them; a stale tunnel manifests as a generic proxy error ("no available server", connection
    refused) that looks like a server-side regression but isn't.
18. **Old VPS**: scale workloads to 0 (`kubectl scale ... --replicas=0`), don't delete, once the
    new VPS is verified — data left in place as a rollback safety net for however long the old
    VPS's term allows. If the old box's term is expiring imminently (hours, not days), state
    plainly in the spec that this migration is effectively one-shot with no real rollback window,
    and budget extra verification time *before* cutover accordingly rather than relying on the
    safety net.

---

## Gotchas — read before you hit them again

### 1. `--bind-address 127.0.0.1` breaks the whole cluster if copied without understanding it

Installing k3s with `INSTALL_K3S_EXEC='... --bind-address 127.0.0.1 ...'` makes the apiserver
listen **only** on `127.0.0.1:6443` — but k3s still advertises the node's **external IP** as the
`kubernetes` Service's endpoint (`<node-ip>:6443`), and nothing listens there. Every in-cluster
call to the apiserver (coredns, the Traefik/local-path/metrics-server install jobs) fails with
`dial tcp <node-ip>:6443: connect: connection refused`, and pods stay stuck
`0/1 Running`/`CrashLoopBackOff` indefinitely.

Don't try to patch around it with `net.ipv4.conf.*.route_localnet=1` either — that only fixes the
*hairpin-to-127.0.0.1* case (bind and advertise both pointing at loopback) and still leaves the
apiserver unreachable from anywhere else. **The actual fix**: don't restrict `--bind-address` in
the first place. Reinstall (`k3s-uninstall.sh` then reinstall) with the default (listens on `0.0.0.0`,
matching how every other node in this project's fleet is configured) — external exposure of `:6443`
is a firewall problem, solved with the actual firewall, not a k3s install flag mismatch. Verify:

```bash
sudo ss -tlnp | grep 6443    # should show 0.0.0.0:6443, not 127.0.0.1:6443
```

### 2. Secrets holding a raw public URL/IP don't migrate for free

A secret key like `MINIO_ENDPOINT` (cluster-internal DNS name, `minio.<ns>.svc.cluster.local:9000`)
survives a migration automatically — nothing about it references the old VPS. A sibling key like
`MINIO_PUBLIC_URL` (`http://<old-ip>:30900`, used to build URLs the API embeds in responses for a
browser to fetch directly) does **not** — it's a raw IP baked into the secret's value, invisible to
any verification that only exercises in-cluster traffic (`curl .../health` from inside a pod, or
even from the host). This class of bug only shows up once a real feature that returns such a URL
to a real client is exercised — grep every Secret's decoded values for the old IP as an explicit
migration step, don't rely on "the health check passed."

### 3. Check every namespace's Ingress, not just the app's

See "Pre-flight audit" above — an internal admin dashboard (Headlamp, Grafana, RabbitMQ mgmt UI,
etc.) with real public DNS can live in its own namespace, easy to miss if the app's own Ingress
uses fake `.local` hostnames and creates a false impression that "this cluster has no real DNS to
worry about."

### 4. CI/CD gaps only surface on the first real trigger, not manual verification

Both migrations covered by this playbook had at least one gap that manual SSH/curl verification
missed entirely and only surfaced when the actual CI/CD path (Jenkins' own SSH identity, Jenkins'
own write path, a scheduled cron) ran for real against the new host. Don't mark a migration "done"
until that's been observed, not just planned for.

---

## Adapter notes — applying this to a future migration

| Item | This playbook's examples | Change to |
|---|---|---|
| SSH alias | `asset-vps-dev` / `asset-vpd-prod` | new alias, or repoint existing (see step 13) |
| Namespace(s) | `tai-san-viet-dev` / `tai-san-viet-prod` + `firecrawl` + `headlamp` | target app's namespaces — audit live, don't assume the list matches a past migration |
| CI/CD host var | `DEV_HOST` / `PROD_HOST` in Jenkinsfiles | whatever env var name the target pipeline uses |
| Public URL secret gotcha | `MINIO_PUBLIC_URL` | any secret key holding `http(s)://<ip>...`, not just MinIO |
