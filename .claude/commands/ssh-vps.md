# SSH + GitHub + VPS Deploy (DEV & PROD)

Generate production-grade instructions and commands to configure SSH + GitHub + VPS deploy for DEV and PROD environments.

---

## STEP 0 — DETERMINE CONTEXT (ask this FIRST)

> **Hỏi 2 câu này TRƯỚC khi làm bất cứ bước nào.** Không đoán, không giả định có cả Dev lẫn Prod.

### STEP 0.0 — Hỏi: có mấy môi trường VPS?

Dùng `AskUserQuestion` hỏi owner: **"Bạn có mấy VPS?"**

| Lựa chọn | Nghĩa | Ảnh hưởng |
|---|---|---|
| **Chỉ Dev** | 1 VPS, môi trường phát triển | **KHÔNG được tắt password SSH** (xem Policy mật khẩu bên dưới) |
| **Chỉ Prod** | 1 VPS, môi trường production | Chỉ tắt password khi **user đồng ý** + đã verify key login |
| **Cả Dev và Prod** | 2 VPS riêng biệt | Thiết lập đủ cả hai; mỗi bên áp đúng policy của nó |

Chỉ xử lý những môi trường user xác nhận có. User chọn "Chỉ Dev" → bỏ qua mọi bước PROD (D/E phần prod, clone prod, deploy prod). User chọn "Chỉ Prod" → bỏ qua mọi bước DEV.

### STEP 0.1 — Hỏi: đặt tên alias SSH thế nào?

Hỏi owner tên alias muốn dùng trong `~/.ssh/config`. Mặc định đề xuất theo tên dự án:

| Môi trường | Alias mặc định đề xuất | Owner có thể đổi |
|---|---|---|
| Dev | `<dự-án>-dev` (vd `taskflow-dev`) | ✅ hoặc dùng `my-vps-dev` |
| Prod | `<dự-án>-prod` (vd `taskflow-prod`) | ✅ hoặc dùng `my-vps-prod` |

> Trong toàn bộ output phía dưới, thay `my-vps-dev` / `my-vps-prod` bằng alias owner đã chốt.
> Nếu owner chưa cho tên dự án → hỏi `<dự-án>` rồi mới sinh alias.

### STEP 0.2 — Chọn kịch bản setup

Sau khi biết số môi trường + alias, hỏi owner kịch bản nào áp dụng:

| Scenario | Description | Questions needed |
|----------|-------------|-----------------|
| **A. Existing Dev VPS** | Dev VPS already configured, SSH key exists, only deploying a new app | 3 questions (GitHub + app name) |
| **B. New Dev VPS** | Brand new VPS, SSH not configured, no key yet | 8 questions (full setup) |
| **C. Prod VPS only** | Deploy to prod only (dev already done) | 4 questions (prod info + GitHub) |

---

## ⚠️ POLICY MẬT KHẨU SSH (MANDATORY — áp cho mọi scenario)

> Đây là quy tắc cứng, đè lên mọi hướng dẫn "disable password" phía dưới.

1. **VPS Dev → KHÔNG BAO GIỜ tắt password authentication.** Giữ `PasswordAuthentication yes`.
   Dev được phép đăng nhập bằng SSH key **hoặc** bằng password bất kỳ. Lý do: dev hay cần vào
   nhanh từ máy khác, reset, chia sẻ trong nhóm — khóa key-only gây kẹt không đáng.
2. **VPS Prod → KHÔNG tự ý tắt password.** Chỉ tắt khi **cả hai** điều kiện đúng:
   - (a) Đã **hỏi user và user đồng ý rõ ràng** tắt password trong prompt hiện tại; VÀ
   - (b) Đã **connect SSH bằng key THÀNH CÔNG** từ một session mới (bằng chứng ở Section G),
     và vẫn còn một session đang mở để rollback.
   Thiếu một trong hai → **giữ nguyên `PasswordAuthentication yes`**, báo user lý do, dừng ở đó.
3. Khi tắt password (chỉ Prod, đã đủ điều kiện): đổi `PasswordAuthentication no`, **giữ lại
   một session SSH đang mở**, test ở terminal mới trước khi đóng session cũ (Section G/H).
4. `PermitRootLogin` và việc tạo deploy user riêng vẫn luôn khuyến nghị cho cả Dev lẫn Prod —
   policy này chỉ nói về **password authentication**, không nới lỏng các mục khác.

---

## STEP 0A — FAST PATH: Existing Dev VPS

> Use this path when the owner already has a configured Dev VPS with SSH key access.
> Skip steps A (keygen), B (ssh config), D (install key), F (harden SSH) — they are already done.

Only collect these 3 values:

| # | Variable | Question |
|---|---|---|
| 1 | `GITHUB_OWNER` | GitHub username or organization? |
| 2 | `GITHUB_REPO` | Repository name? |
| 3 | `APP_NAME_DEV` | App name for this project on Dev VPS? (used for folder path + Docker) |

Then confirm the existing SSH alias works:
```bash
ssh my-vps-dev "echo connected"
```

If it works → jump directly to **Step I (Port Conflict Check)** → **Step K (Clone)** → **Step M (Deploy)**.

If it fails → fall back to Step 0B (full setup).

---

## STEP 0B — FULL SETUP: New VPS or First-Time Setup

> Use this path when the VPS is brand new or SSH has never been configured.

Collect all 8 values:

| # | Variable | Question to ask owner |
|---|---|---|
| 1 | `DEV_VPS_IP` | What is the IP address of the DEV VPS? |
| 2 | `DEV_DEPLOY_USER` | What is the deploy username on the DEV VPS? |
| 3 | `PROD_VPS_IP` | What is the IP address of the PROD VPS? |
| 4 | `PROD_DEPLOY_USER` | What is the deploy username on the PROD VPS? |
| 5 | `GITHUB_OWNER` | What is the GitHub username or organization name? |
| 6 | `GITHUB_REPO` | What is the GitHub repository name? |
| 7 | `APP_NAME_DEV` | What is the app name on the DEV VPS? (used for PM2/Docker/path) |
| 8 | `APP_NAME_PROD` | What is the app name on the PROD VPS? (used for PM2/Docker/path) |

---

## GOALS

1. Local machine generates an SSH key — access VPS without entering a password each time.
2. Public key correctly configured for GitHub via SSH.
3. The VPS instances the owner confirmed (Dev, Prod, or both) accept deploys directly from local via SSH.
4. Security: key-based SSH access + root login disabled. **Password login follows the mandatory
   password policy above** — never disabled on Dev; on Prod only after owner approval + a verified
   key login (NOT disabled by default).

---

## OUTPUT FORMAT

Output must include all of the following sections:

- **A.** Proposed architecture
- **B.** Commands to run on LOCAL machine
- **C.** Commands to run on DEV VPS
- **D.** Commands to run on PROD VPS
- **E.** Config file contents to create/edit
- **F.** Hardening per environment (Dev keeps password; Prod disables only after approval + verified key login)
- **G.** Hardening checklist
- **H.** Deploy flow — Dev: push to GitHub → pull on VPS → build/restart. Prod: **tag first** → push tag → checkout tag on VPS → build/restart

---

## STEP-BY-STEP DETAILS

### A. GENERATE SSH KEY — run on LOCAL

```bash
# Generate key
ssh-keygen -t ed25519 -C "my-vps-deploy" -f ~/.ssh/id_ed25519_vps_deploy

# View public key
cat ~/.ssh/id_ed25519_vps_deploy.pub
```

> If a passphrase is set, show how to add it to `ssh-agent` to avoid re-entering it every time.

---

### B. CONFIGURE `~/.ssh/config` — on LOCAL

```
# DEV
Host my-vps-dev
  HostName     [ASK OWNER: DEV_VPS_IP]
  User         [ASK OWNER: DEV_DEPLOY_USER]
  Port         22
  IdentityFile ~/.ssh/id_ed25519_vps_deploy
  IdentitiesOnly yes

# PROD
Host my-vps-prod
  HostName     [ASK OWNER: PROD_VPS_IP]
  User         [ASK OWNER: PROD_DEPLOY_USER]
  Port         22
  IdentityFile ~/.ssh/id_ed25519_vps_deploy
  IdentitiesOnly yes

# GitHub
Host github.com
  HostName     github.com
  User         git
  IdentityFile ~/.ssh/id_ed25519_vps_deploy
  IdentitiesOnly yes
```

---

### C. ADD PUBLIC KEY TO GITHUB

1. Copy the contents of `~/.ssh/id_ed25519_vps_deploy.pub`
2. Go to **GitHub → Settings → SSH and GPG keys → New SSH key**
3. Paste and save
4. Test the connection:

```bash
ssh -T git@github.com
```

> If using the same key for both **authentication** and **signing**, upload each separately to the correct section.

---

### D. INSTALL PUBLIC KEY ON DEV VPS — run on DEV VPS

```bash
# Copy key from local (run on LOCAL)
ssh-copy-id -i ~/.ssh/id_ed25519_vps_deploy.pub [ASK OWNER: DEV_DEPLOY_USER]@[ASK OWNER: DEV_VPS_IP]

# Or manually on DEV VPS
mkdir -p ~/.ssh
chmod 700 ~/.ssh
nano ~/.ssh/authorized_keys   # paste public key content here
chmod 600 ~/.ssh/authorized_keys
```

> Create a dedicated deploy user — never deploy as `root`.

---

### E. INSTALL PUBLIC KEY ON PROD VPS — run on PROD VPS

```bash
# Copy key from local (run on LOCAL)
ssh-copy-id -i ~/.ssh/id_ed25519_vps_deploy.pub [ASK OWNER: PROD_DEPLOY_USER]@[ASK OWNER: PROD_VPS_IP]

# Or manually on PROD VPS
mkdir -p ~/.ssh
chmod 700 ~/.ssh
nano ~/.ssh/authorized_keys   # paste public key content here
chmod 600 ~/.ssh/authorized_keys
```

---

### F. HARDEN SSH — áp đúng Policy mật khẩu theo từng môi trường

> Đọc lại **Policy mật khẩu SSH** ở đầu file trước khi sửa. `PasswordAuthentication` đặt khác nhau
> giữa Dev và Prod — không copy cùng một block cho cả hai.

Must check and update **all** of the following (not just the main file):
- `/etc/ssh/sshd_config`
- `/etc/ssh/sshd_config.d/*.conf`  (drop-in có thể đè file chính — kiểm cả hai)

**Cấu hình cho VPS DEV** (password LUÔN bật):

```
PermitRootLogin              prohibit-password
PasswordAuthentication       yes      # ⬅ Dev: KHÔNG tắt — cho phép key hoặc password
PubkeyAuthentication         yes
PermitEmptyPasswords         no
```

**Cấu hình cho VPS PROD** — mặc định vẫn để password bật:

```
PermitRootLogin              prohibit-password
PasswordAuthentication       yes      # ⬅ MẶC ĐỊNH: giữ yes
PubkeyAuthentication         yes
PermitEmptyPasswords         no
```

→ **Chỉ** đổi dòng dưới đây thành `no` khi đã đủ 2 điều kiện ở Policy (user đồng ý + key login
đã verify thành công ở Section G), và vẫn còn 1 session SSH đang mở:

```
# Prod, SAU KHI user đồng ý + đã verify key login (Section G):
PasswordAuthentication       no
KbdInteractiveAuthentication no
ChallengeResponseAuthentication no
# AuthenticationMethods publickey      # chỉ thêm khi đã chắc chắn key-only hoạt động
```

> ❌ KHÔNG đặt `PasswordAuthentication no` hay `AuthenticationMethods publickey` trên Dev.
> ❌ KHÔNG đặt chúng trên Prod khi chưa hỏi user và chưa verify key login — sẽ tự khóa mình ra ngoài.

**Additional recommended options (cả hai môi trường):**

```
AllowUsers [ASK OWNER: DEV_DEPLOY_USER]    # DEV VPS only
AllowUsers [ASK OWNER: PROD_DEPLOY_USER]   # PROD VPS only
```

**After editing:**

```bash
sudo sshd -t                                          # validate config first
sudo systemctl restart ssh || sudo systemctl restart sshd
```

---

### G. VERIFY KEY LOGIN — bắt buộc trước khi tắt password (chỉ Prod)

> **QUAN TRỌNG:** Không đóng session SSH hiện tại trước khi test. Giữ nó làm đường rollback.

Trên **Prod**, trước khi được phép đổi `PasswordAuthentication no`, phải chứng minh key login
hoạt động từ một session MỚI:

```bash
# Mở terminal MỚI, đăng nhập CHỈ bằng key (ép tắt password để chắc key tự vào được)
ssh -o PreferredAuthentications=publickey -o PasswordAuthentication=no <prod-alias> "echo KEY_LOGIN_OK"
```

- In ra `KEY_LOGIN_OK` → điều kiện (b) của Policy đã đạt. Kết hợp với user đã đồng ý (điều kiện a)
  → mới được sang Section F đặt `PasswordAuthentication no`, rồi `sshd -t` + restart, rồi test lại.
- Không in ra / lỗi → **key chưa vào được**. Giữ nguyên password bật, quay lại Section D/E cài key,
  KHÔNG tắt password.

**Dev:** chỉ cần xác nhận alias vào được là xong — **không tắt password ở bất kỳ trường hợp nào**:

```bash
ssh <dev-alias> "echo connected"
```

---

### H. SAFE ROLLBACK (if configuration breaks)

```bash
# Backup BEFORE editing
sudo cp /etc/ssh/sshd_config /etc/ssh/sshd_config.bak
sudo cp -r /etc/ssh/sshd_config.d/ /etc/ssh/sshd_config.d.bak/

# Validate after editing (required)
sudo sshd -t

# If broken — restore from the still-open SSH session
sudo cp /etc/ssh/sshd_config.bak /etc/ssh/sshd_config
sudo systemctl restart ssh
```

---

### I. PORT CONFLICT CHECK — run BEFORE cloning on DEV VPS

> **MANDATORY:** The Dev VPS is shared across multiple projects. Before deploying a new app, you MUST verify that its ports do not conflict with existing services.

**Step 1 — Check what is currently running on the Dev VPS:**

```bash
ssh my-vps-dev "sudo ss -tlnp | grep -E ':(8080|8082|8083|8084|3000|3002|3003|3004|5432|5433|5434|5435|6379|6380|6381|6382)'"
```

Or check all listening ports at once:

```bash
ssh my-vps-dev "sudo ss -tlnp"
```

**Step 2 — Review the Port Registry in `.claude/references/multi-app-infra.md`:**

| App | API port | Frontend port | DB port | Redis port |
|-----|----------|---------------|---------|------------|
| TaskFlow | 8080 | 3000 | 5432 | 6379 |
| App 2 | 8082 | 3002 | 5434 | 6381 |
| App 3 | 8083 | 3003 | 5435 | 6382 |
| App 4 | 8084 | 3004 | 5436 | 6383 |

**Step 3 — Pick the next unused port set. Never reuse a port from the table above.**

**Step 4 — Update the Port Registry in `multi-app-infra.md` with the new app's ports before proceeding.**

**Step 5 — Confirm no Docker containers are occupying the chosen ports:**

```bash
ssh my-vps-dev "docker ps --format 'table {{.Names}}\t{{.Ports}}'"
```

> If any port conflict is found — stop. Choose different ports. Do NOT proceed until all ports are free.

---

### K. CLONE REPO ON DEV VPS

```bash
git clone git@github.com:[ASK OWNER: GITHUB_OWNER]/[ASK OWNER: GITHUB_REPO].git \
  /var/www/[ASK OWNER: APP_NAME_DEV]
```

| Parameter | DEV value |
|-----------|-----------|
| Directory | `/var/www/[ASK OWNER: APP_NAME_DEV]` |
| Branch | `develop` or `dev` |
| PM2 name | `[ASK OWNER: APP_NAME_DEV]` |
| Domain | `dev.example.com` |

---

### L. CLONE REPO ON PROD VPS

```bash
git clone git@github.com:[ASK OWNER: GITHUB_OWNER]/[ASK OWNER: GITHUB_REPO].git \
  /var/www/[ASK OWNER: APP_NAME_PROD]
```

| Parameter | PROD value |
|-----------|------------|
| Directory | `/var/www/[ASK OWNER: APP_NAME_PROD]` |
| Branch | `main` or `master` |
| PM2 name | `[ASK OWNER: APP_NAME_PROD]` |
| Domain | `example.com` |

---

### M. DEPLOY — DEV VPS (push GitHub → pull trên VPS → deploy)

> **Luồng bắt buộc, đúng thứ tự.** Không sửa code trực tiếp trên VPS. VPS chỉ **kéo code từ
> GitHub** về rồi build/restart.

**Bước 1 — Trên LOCAL: đẩy code lên GitHub trước.**

```bash
git add -A
git commit -m "feat: <mô tả>"
git push origin develop        # nhánh dev (hoặc 'dev' tùy repo)
```

**Bước 2 — Trên DEV VPS: kéo code về rồi deploy.**

```bash
ssh <dev-alias>                 # alias đã chốt ở STEP 0.1
cd /var/www/[ASK OWNER: APP_NAME_DEV]
git pull origin develop        # kéo đúng commit vừa push
```

Rồi chạy script deploy (một trong hai):

```bash
# Option 1: PM2
set -e
cd /var/www/[ASK OWNER: APP_NAME_DEV]
git pull origin develop
npm ci && npm run build
pm2 restart [ASK OWNER: APP_NAME_DEV]

# Option 2: Docker
set -e
cd /var/www/[ASK OWNER: APP_NAME_DEV]
git pull origin develop
docker compose up -d --build
```

> Dev deploy **không cần tag** — chạy thẳng từ nhánh `develop`.

---

### N. DEPLOY — PROD VPS (⚠ PHẢI ĐÓNG GÓI TAG TRƯỚC, rồi mới pull → deploy)

> **Luồng y hệt Dev NHƯNG thêm bước tag bắt buộc ở đầu.** Prod **không bao giờ** deploy từ
> `main` HEAD trần hay từ commit chưa gắn tag. **Quên tag = coi như chưa deploy** — dừng lại tag trước.

**Bước 0 — Trên LOCAL: đóng gói phiên bản bằng tag (KHÔNG ĐƯỢC BỎ QUA).**

```bash
git checkout main
git pull origin main
git tag vX.Y.Z                 # semver; tag này là cái Prod sẽ checkout
git push origin vX.Y.Z         # đẩy cả tag lên GitHub
```

- Mỗi lần deploy prod = một tag mới. Tag là mốc để rollback (checkout tag cũ khi hỏng).
- Chưa có tag trên GitHub → **không sang Bước 2**.

**Bước 1 — Trên LOCAL: (nếu có nhánh prod riêng) đẩy code lên GitHub trước khi tag.** Nếu prod
deploy theo tag thì Bước 0 đã đủ; nếu theo nhánh thì `git push origin main` trước rồi mới tag.

**Bước 2 — Trên PROD VPS: kéo tag về rồi deploy.**

```bash
ssh <prod-alias>
cd /var/www/[ASK OWNER: APP_NAME_PROD]
git fetch --tags --force
git checkout vX.Y.Z            # checkout đúng TAG, không phải nhánh main trần
```

Rồi chạy script deploy (một trong hai):

```bash
# Option 1: PM2
set -e
cd /var/www/[ASK OWNER: APP_NAME_PROD]
git fetch --tags --force
git checkout vX.Y.Z
npm ci && npm run build
pm2 restart [ASK OWNER: APP_NAME_PROD]

# Option 2: Docker
set -e
cd /var/www/[ASK OWNER: APP_NAME_PROD]
git fetch --tags --force
git checkout vX.Y.Z
docker compose up -d --build
```

**Rollback khi hỏng:** `git checkout v<phiên-bản-trước>` rồi build + restart lại.

> Deploy prod là thao tác ngoài phạm vi — cần user cho phép rõ ràng trước khi chạy (xem deploy gate
> trong [`.claude/references/deploy-workflow.md`](../references/deploy-workflow.md)).

---

## MANDATORY SECURITY CHECKLIST

- [ ] Never commit the private key to the repo
- [ ] Never copy the private key to the VPS (only the public key goes in `authorized_keys`)
- [ ] File permissions: `~/.ssh` = `700`, `authorized_keys` = `600`
- [ ] Never deploy as `root` — use a dedicated deploy user per environment
- [ ] **Dev VPS: password authentication LEFT ON** — never disabled
- [ ] **Prod VPS: password disabled ONLY after** (a) owner approved in the current prompt AND (b) key login verified from a fresh session (Section G); otherwise left ON
- [ ] Before any password-disable on Prod: a second SSH session stays open for rollback
- [ ] SSH aliases match what the owner chose (`<dự-án>-dev` / `<dự-án>-prod` or custom)
- [ ] GitHub Actions: use a separate deploy key (read-only if appropriate)
- [ ] For higher security, use separate keys per environment:
  ```
  ~/.ssh/id_ed25519_vps_dev
  ~/.ssh/id_ed25519_vps_prod
  ```
