# Tích hợp + adoption checklist đầy đủ

> Nối hệ thống vào thực tế (CI, merge queue, flags, rollback) + lộ trình áp dụng theo giai đoạn.
> Nguồn: blog Anthropic. Phần "Repo này" là ánh xạ sang các command/skill sẵn có.

## Mục lục
1. Tích hợp
2. Setup options
3. Adoption checklist (4 giai đoạn)
4. Context sharing
5. Ánh xạ sang repo này

---

## 1. Tích hợp

- **PR comments:** inline, gắn **severity**, mỗi comment đòi **sửa** hoặc **lý do resolve**.
- **Required status checks:** security review + bug review **chặn merge** khi còn finding mở; CI chặn khi fail.
- **Merge queue:** re-validate lại trên `main` mới nhất + thay đổi áp vào → 2 PR pass lẻ không phá main chung.
- **Sau merge:** flags (tắt không cần deploy), staged rollout (`latest` → `stable`), rollback 1 bước.

## 2. Setup options (sản phẩm/công cụ blog nêu)

- **Code Review for Claude Code** — GA trên Team/Enterprise; review AI mỗi PR, admin đặt Quick/Standard/Deep.
- **Claude Code GitHub Action** — chạy review trong CI.
- **`/code-review`** — bản local nhẹ của review AI (built-in).
- **`/security-review`** + **open-source security review GitHub Action** — tầng bảo mật.

## 3. Adoption checklist (4 giai đoạn — bắt đầu chặt, nới theo bằng chứng)

**A. Trước PR**
- [ ] Cho agent **checks chạy được** (test/build/lint) + đòi bằng chứng (không "pass" suông).
- [ ] **CLAUDE.md ngắn**; thêm formatter/linter hook.
- [ ] Chạy `/code-review` + `/security-review` (repo này: `/security-review-pro`) **local**.
- [ ] Thêm **REVIEW.md** cho vùng quan trọng ([review-md.md](review-md.md)).

**B. Mỗi PR**
- [ ] **Require CI**; thêm "**Testing / Risk / How to revert**" vào PR template.
- [ ] **Pilot AI reviewer trên MỘT repo**, tune vài tuần, rồi mới mở rộng.
- [ ] Thêm **security review**; require thread resolved.
- [ ] **Cap vòng** (round cap 3, diff-only re-review) ([convergence.md](convergence.md)).

**C. Duyệt**
- [ ] Định **risk tier theo thay đổi**, bắt đầu strict, nới dần theo bằng chứng ([risk-tiers.md](risk-tiers.md)).
- [ ] Giữ **đường nhẹ cho tác giả tin cậy**.
- [ ] **CODEOWNERS** cho path nhạy cảm (auth/billing/CI/installer) → luôn cần người.

**D. Sau merge**
- [ ] **Merge queue** + flags + **staged rollout** + **rollback 1 bước**.
- [ ] Dựng **eval set từ incident**; đo **thời gian con người** với revert + incident làm lan can.

## 4. Context sharing (việc thứ 2 của review)

Thay vì đọc từng diff: nhờ Claude **viết explainer** cho đúng slice mình cần (phản ánh code *hiện
tại*), hoặc dựng **visualization nhỏ**. Đọc diff tầm thường dạy ít; explainer cho module sắp sửa dạy
nhiều. Kênh Slack mở để thấy việc đang làm.

**Repo này:** [diagram-design](../../diagram-design/SKILL.md) (sơ đồ có gu),
[achitecture-plan](../../../commands/achitecture-plan.md) (ARCHITECTURE.md), explainer `*-flow.md`
(CLAUDE.md đã quy ước không auto-import các file này — đọc on-demand).

## 5. Ánh xạ sang repo này

| Thành phần (blog) | Dùng gì ở repo này |
|---|---|
| AI review mỗi PR (tầng 2) | [`/security-review-pro`](../../../commands/security-review-pro.md) cho bug + security; built-in `/code-review` cho bản nhẹ |
| find → verify → filter | đã đóng gói trong `/security-review-pro`; tuỳ biến bằng Workflow ([find-verify-filter.md](find-verify-filter.md)) |
| CI bắt buộc + branch protection | [cicd](../../../commands/cicd.md) §3-4, [cicd-ai](../../../commands/cicd-ai.md) |
| Risk tier + CODEOWNERS + dismiss-on-new-commit | [risk-tiers.md](risk-tiers.md) + [cicd](../../../commands/cicd.md) §3 |
| Staged rollout / rollback | [deploy-workflow](../../../references/deploy-workflow.md) (rc→stable, tag-based), [ha](../../ha/SKILL.md) (failover = rollback) |
| Merge queue + feature-flag | **Gap: repo chưa có merge-queue + feature-flag system thật** — cần dựng khi áp dụng (device-fingerprint KHÔNG phải feature-flag) |
| Phát hiện & incident review (tầng 7) | [prod-incident](../../prod-incident/prod-incident.md), [monitoring](../../monitoring/monitoring.md), [observability](../../../commands/observability.md) |
| Eval-from-incidents | [ai-eval-pipeline](../../../commands/ai-eval-pipeline.md) (golden dataset = incident set) |
| Pre-PR verify (test đúng tầng) | [qa-testing](../../qa-testing/SKILL.md), [unit-tests](../../../commands/unit-tests.md) |
| Audit repo lạ trước khi tin | [`/repo-scan`](../../../commands/repo-scan.md) |
| Nightly review code cũ (cron) | [jenkins](../../jenkins/SKILL.md) |

> Skill này **không thay** các command trên — nó là **lớp phương pháp** gắn chúng thành một hệ thống
> review 7 tầng mạch lạc. Khi review một PR cụ thể → vẫn gọi `/security-review-pro` / `/code-review`.
