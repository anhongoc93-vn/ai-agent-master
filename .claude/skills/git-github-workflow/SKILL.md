---
name: git-github-workflow
description: >-
  Quy trình Git & GitHub cho AI vibe coding (Claude Code, Codex, Cursor): chọn đúng công cụ
  (git CLI cho working tree, gh hoặc GitHub MCP cho Issue/PR/CI, SSH cho clone/pull/push), mỗi
  việc một branch, mỗi agent song song một worktree, rà diff và secret trước commit, mở PR, chờ CI,
  merge khi đủ điều kiện, khôi phục bằng thao tác không phá huỷ, báo cáo theo mẫu. Dùng khi user
  nói "tạo branch", "worktree", "commit", "push", "tạo PR", "xem CI", "merge", "revert", "chạy
  nhiều agent song song", "quy trình git cho AI", hoặc khi một task code sắp chạm tới git/GitHub.
argument-hint: "[mô tả tính năng hoặc bước: branch|commit|pr|ci|merge|revert]"
---

# /git-github-workflow — Git & GitHub cho AI vibe coding

> Mục tiêu: dùng đúng một công cụ cho mỗi việc, bảo vệ lịch sử Git và nhánh `main`, cho nhiều
> agent làm song song mà không ghi đè nhau. Không tuyên bố "xong" khi chưa có bằng chứng.

## Thẩm quyền: luôn kiểm trước

Policy [write-guard](../policies/write-guard.md) của repo **thắng** skill này.

| Thao tác | Được làm khi |
|---|---|
| `status`, `diff`, `log`, `branch` (xem), `gh pr view`, `gh run list` | Luôn được |
| Tạo branch / worktree, `add`, `commit` | User giao task code, hoặc yêu cầu commit rõ |
| `push`, tạo PR | User yêu cầu trong prompt hiện tại |
| Merge, xoá branch, deploy | User nói rõ trong prompt hiện tại. Merge vào `main` còn cần CI xanh + review |
| `reset --hard`, `clean -fd`, force push, xoá nhánh của người khác | **Không bao giờ tự làm.** Chỉ khi user ra lệnh đúng thao tác đó |

Thiếu quyền ở bước nào → làm xong các bước trước, báo rõ, **dừng đúng bước đó**.

---

## 1. Chọn công cụ (đọc bảng này, đừng gọi trùng)

| Việc | Công cụ | Ghi chú |
|---|---|---|
| Xem thay đổi, lịch sử, branch, worktree, commit, revert | `git` | Mọi thao tác trên working tree |
| Clone / fetch / pull / push | `git` (+ SSH nếu remote là `git@github.com:`) | SSH chỉ là cách xác thực, không thay `git` |
| Issue, PR, review, GitHub Actions | `gh` | Mặc định khi có terminal và `gh auth status` OK |
| Như trên nhưng không có `gh` hoặc cần thao tác có cấu trúc | GitHub MCP | **Không** làm cùng một việc qua cả `gh` lẫn MCP |
| Deploy VPS | CI/CD đã duyệt, hoặc theo [deploy-workflow](../../references/deploy-workflow.md) | Không tự đưa lên production |

Kiểm môi trường một lần ở đầu phiên (không lặp lại mỗi bước):

```bash
git rev-parse --show-toplevel && git remote get-url origin   # repo nào, remote SSH hay HTTPS
gh auth status 2>&1 | head -3                                 # gh có dùng được không
```

---

## 2. Luồng 6 bước

```
[1] Nhận yêu cầu → [2] Branch / worktree → [3] Code + test
       → [4] Diff → commit → push → [5] PR → CI → review → [6] Merge khi đạt
```

### Bước 1 — Nhận yêu cầu, xem hiện trạng

```bash
git status --short --branch
git log --oneline -5
```

- Chốt mục tiêu, phạm vi, tiêu chí hoàn thành.
- Working tree đang bẩn → **không** stash/reset để làm "sạch". Hỏi user, hoặc tách việc mới sang worktree riêng (bước 2).
- Ghi nhớ file nào có sẵn từ trước để không commit nhầm việc của người khác.

### Bước 2 — Một việc một branch, một agent một worktree

```bash
git fetch origin
# Một agent: branch mới từ main mới nhất
git switch -c feat/order-management origin/main

# Nhiều agent song song: mỗi agent một worktree + một branch, thư mục riêng
git worktree add ../<repo>-order -b feat/order-management origin/main
git worktree list
```

- Tên branch: `feat/…`, `fix/…`, `chore/…`, `docs/…`, kebab-case.
- Hai agent **không** cùng sửa một working tree. Chia việc theo [multi-agent](../../rules/multi-agent.md) (tối đa 5 song song).
- Xong việc mới dọn: `git worktree remove ../<repo>-order` (chỉ worktree do chính mình tạo, đã push hoặc user đồng ý bỏ).

### Bước 3 — Code và chạy test

- Chạy kiểm tra đúng mức tác động: lint → typecheck → unit → integration → E2E.
- Dùng lệnh thật của dự án (`package.json` scripts, `Makefile`, CI workflow), không đoán lệnh.
- Ghi lại 3 nhóm: **đã chạy và qua**, **đã chạy và lỗi**, **chưa chạy (vì sao)**. Chưa chạy thì không được nói "test pass".

### Bước 4 — Rà diff, commit, push

```bash
git diff --stat && git diff               # đọc thật, không commit mù
git add <đúng các file của task>          # tránh `git add .` khi working tree có việc khác
git diff --cached --name-only
```

Chặn secret trước khi commit:

```bash
git diff --cached --name-only | grep -Ei '(^|/)\.env($|\.)|\.pem$|id_(rsa|ed25519)$|\.p12$|credentials' \
  && echo "DỪNG: có file nhạy cảm trong staged"
# Có TruffleHog thì quét thêm phần staged (xem skill trufflehog, references/ci-precommit.md):
# trufflehog git file://. --since-commit HEAD --branch HEAD --results=verified,unknown --fail --trust-local-git-config
```

```bash
git commit -m "feat(orders): add order management list and filters"
git push -u origin HEAD                    # chỉ khi user cho phép push
```

- Commit message theo Conventional Commits, nói **cái gì + vì sao**, kèm dòng attribution nếu dự án yêu cầu.
- Pre-commit hook fail → sửa nguyên nhân rồi tạo commit **mới**. Không `--no-verify`, không `--amend` commit đã push.
- Push bị từ chối vì nhánh đã đổi → `git pull --rebase` trên **branch của mình**, chạy lại test, push lại. Không force push.

### Bước 5 — PR, CI, review

```bash
gh pr create --base main --title "feat(orders): order management" --body-file /tmp/pr.md
gh pr checks --watch                       # chờ CI, không đoán kết quả
gh run view <run-id> --log-failed          # CI đỏ: đọc đúng phần log lỗi
gh pr view --comments                      # đọc phản hồi review
```

Thân PR tối thiểu: mục tiêu · thay đổi chính · test đã chạy (pass/fail/not run) · rủi ro · việc còn lại.

- CI đỏ → sửa trên cùng branch, commit mới, push, chờ lại. Không tắt check, không skip test để cho xanh.
- Có comment review → trả lời bằng commit sửa, không resolve hộ reviewer.

### Bước 6 — Merge khi đạt

Chỉ merge khi **đủ cả 3**: CI xanh · review đạt · user đã cho phép merge.

```bash
gh pr view --json state,mergeable,reviewDecision,statusCheckRollup \
  --jq '{state,mergeable,reviewDecision,checks:[.statusCheckRollup[].conclusion]}'
gh pr merge --squash            # hoặc --merge theo quy ước repo; --delete-branch chỉ khi được phép
```

Xung đột merge → giải trên branch của mình, chạy lại test, push. Không merge "tạm" rồi sửa sau.

---

## 3. Khôi phục: ưu tiên thao tác không phá huỷ

| Muốn | Làm | Tránh |
|---|---|---|
| Bỏ một commit đã lên remote | `git revert <sha>` → commit mới | `reset --hard` + force push |
| Gỡ file khỏi staged | `git restore --staged <file>` | `git reset --hard` |
| Bỏ sửa của một file **do mình làm** | `git restore <file>` (đã xem diff trước) | `git checkout .` cả repo |
| Lấy lại commit "mất" | `git reflog` → `git switch -c rescue <sha>` | Xoá branch, clean |
| Sửa lại branch của mình đã push | commit mới; force chỉ khi user cho phép: `git push --force-with-lease` | `--force` trần |

Secret đã lỡ commit/push → **thu hồi key trước**, dọn lịch sử sau. Xem skill [trufflehog](../trufflehog/SKILL.md).

---

## 4. Quyết định nhanh

```
Sửa code / xem diff / branch / commit?          -> git
Issue / PR / review / Actions?                  -> gh  (không có gh -> GitHub MCP)
Clone / pull / push?                            -> git (+ SSH nếu remote SSH)
Nhiều agent cùng lúc?                           -> mỗi agent: 1 branch + 1 worktree
Push / merge / deploy / thao tác phá huỷ?       -> kiểm quyền; chưa được giao thì hỏi
```

---

## 5. Báo cáo sau mỗi nhiệm vụ

```text
Tính năng / lỗi đã xử lý:
Các file đã thay đổi:
Branch / worktree:
Commit (nếu có):
Kiểm thử đã chạy và kết quả:   (pass / fail / chưa chạy + lý do)
Issue / PR (nếu có):
Rủi ro hoặc việc còn lại:
Trạng thái push / merge / deploy:
```

Bàn giao sang phiên/agent khác giữa chừng → dùng skill [context-handoff](../context-handoff/SKILL.md).

---

## Anti-patterns

- Gọi cùng một thao tác qua cả `gh` và GitHub MCP → tốn token, dễ tạo PR/issue trùng.
- `git add .` khi working tree có thay đổi không thuộc task → commit lẫn việc của người khác.
- Stash / reset / clean để working tree "trông sạch" trước khi làm.
- Hai agent sửa chung một thư mục → ghi đè nhau, diff không truy được ai sửa gì.
- Tuyên bố "test pass" khi chưa chạy, hoặc merge khi CI còn đỏ / đang chạy.
- `--no-verify`, `--amend` commit đã push, `--force` trần, `reset --hard` trên nhánh chung.
- Commit `.env`, private key, token; in private key ra log để "kiểm tra SSH".
- Tự merge vào `main` hay deploy chỉ vì "code đã xong".

## Checklist trước khi kết thúc

- [ ] Đúng branch/worktree, không đụng việc có sẵn của người khác
- [ ] Đã đọc diff; staged chỉ gồm file của task; không có secret
- [ ] Test liên quan đã chạy, báo rõ pass / fail / chưa chạy
- [ ] Push, PR, merge chỉ làm trong phạm vi user cho phép
- [ ] CI đã xem kết quả thật (`gh pr checks`), không đoán
- [ ] Báo cáo theo mẫu mục 5
