# Architecture Sync — Chốt kiến trúc trước khi code, cập nhật ngay khi kiến trúc đổi

> **Level:** MANDATORY.
> **Rule:**
> (1) Bắt đầu làm việc trên một dự án mà **chưa có tài liệu kiến trúc** → chạy `/achitecture-plan`
> (tên lệnh viết đúng như vậy) để dựng tài liệu kiến trúc và để **user chốt** trước khi viết code mới.
> (2) Sau đó, mỗi khi code làm **thay đổi kiến trúc** (thêm service, module, bảng DB, tích hợp ngoài,
> endpoint, job, biến môi trường...) → **PHẢI** cập nhật tài liệu kiến trúc **trong cùng lượt làm việc**.
> Không để tài liệu lệch với code.
>
> Rule này là uỷ quyền thường trực để sửa **đúng 2 file**: file kiến trúc và README index của nhóm
> `docs/02-ky-thuat/`. Mọi file khác vẫn theo [write-guard](../skills/policies/write-guard.md).

---

## File đích

| Trường hợp | File kiến trúc |
|---|---|
| Mặc định | `docs/02-ky-thuat/architecture.md` (theo [docs-placement](docs-placement.md)) |
| Dự án **đã có** file kiến trúc ở chỗ khác (vd. `ARCHITECTURE.md` ở gốc) | Dùng file đó, **không tự di chuyển**. Hỏi user 1 lần có muốn chuyển vào `docs/02-ky-thuat/` không |

`/achitecture-plan` ghi output vào đúng file này (thay cho `ARCHITECTURE.md` ở gốc).
Tạo file mới → thêm 1 dòng vào `docs/02-ky-thuat/README.md` (theo docs-placement).

**Header bắt buộc** ở đầu file (để phát hiện tài liệu bị lệch):

```markdown
> Cập nhật: YYYY-MM-DD · Đồng bộ tới commit: `abc1234` · Trạng thái: ✅ Đã chốt (YYYY-MM-DD)
```

Ký hiệu dùng trong file: ✅ có trong code · 🔲 đã chốt, chưa code · ⚠️ lệch / cần xem lại · ~~gạch~~ đã bỏ.

**Mục cuối file — "Lịch sử thay đổi kiến trúc"**, mỗi lần cập nhật ghi 1 dòng:
`- YYYY-MM-DD · <commit> · <thay đổi> · mục: §4, §5, §9`

---

## Không áp dụng khi

- Repo chỉ chứa tài liệu / cấu hình agent (vd. repo chỉ có `.claude/`), không có code ứng dụng.
- Lượt làm việc chỉ hỏi đáp, đọc code, viết tài liệu, sửa test, hoặc sửa lỗi bên trong một hàm mà
  không đổi ranh giới hệ thống (xem bảng ở Trigger 1).

---

## Trigger 0 — Bắt đầu dự án: chốt kiến trúc trước khi code

Áp dụng khi task cần **viết/sửa code ứng dụng** mà dự án **chưa có** file kiến trúc.

1. **Dự án đã có code** → chạy `/achitecture-plan` trên toàn bộ source. Repo lớn → chia agent theo
   [multi-agent](multi-agent.md) (tối đa 5 agent song song, mỗi agent một nhóm mục). Giữ đúng luật của
   lệnh: chỉ ghi thứ có trong code, không tìm thấy → `> Not Found`.
2. **Dự án mới, chưa có code** → không có gì để `/achitecture-plan` đọc. Dựng **kiến trúc mục tiêu** từ
   spec / `/build` Technical Plan / `/system-design`, cùng khung mục với `/achitecture-plan`, mọi thành
   phần đánh dấu 🔲. Sơ đồ hệ thống (§4) vẫn bắt buộc.
3. Tóm tắt cho user (stack, các service/module, sơ đồ §4, những chỗ `Not Found` hoặc rủi ro) rồi hỏi
   chốt bằng `AskUserQuestion`. User sửa → cập nhật → hỏi lại.
4. User chốt → ghi header `Trạng thái: ✅ Đã chốt (ngày)` + commit hiện tại → **mới bắt đầu code**.
5. Chỉ bỏ qua bước chốt khi user nói rõ trong prompt hiện tại (vd. "bỏ qua chốt kiến trúc"). Khi đó vẫn
   tạo file, ghi `Trạng thái: ⚠️ Chưa chốt`, và nhắc lại 1 lần ở lượt sau.

---

## Trigger 1 — Code vừa đổi kiến trúc → cập nhật ngay

Chỉ ghi ✅ cho thứ **đã có trong code** (file đã được tạo/sửa trong lượt này). Chưa code xong → 🔲.

| Thay đổi trong code | Cập nhật mục (theo khung `/achitecture-plan`) |
|---|---|
| Thêm/bỏ **service**, app, container (`docker-compose*`, k8s, worker riêng) | §1 Tổng quan · §4 Sơ đồ · §20 Deployment · §27 Phụ lục |
| Thêm/bỏ **module**/domain (`internal/<x>`, `src/features/<x>`, NestJS module, Django app) | §3 Thư mục · §5 Module · §12 Dependency graph |
| Thêm/đổi **bảng, cột quan trọng, index, quan hệ** (migration) | §9 Database + ER diagram |
| Thêm/đổi **nhóm endpoint**, route prefix, versioning, format lỗi/response | §10 API · §6 Request flow nếu đổi middleware |
| Thêm/đổi **auth, role, permission** | §7 Authentication · §8 Authorization |
| Thêm **tích hợp ngoài** (Stripe, S3/R2, email, AI API, webhook) | §13 External services · §4 Sơ đồ · §17 Security |
| Thêm **queue, cron, job nền**, consumer | §11 Business flow (sequence) · §13 · §4 |
| Thêm **biến môi trường**, config file, secret | §14 Configuration (tên biến + mục đích, **không** ghi giá trị) |
| Đổi **framework, ORM, thư viện lõi**, version runtime | §2 Tech stack |
| Đổi **cổng, domain, CI/CD, volume, network** | §20 Deployment |
| Đổi cache, logging, rate limit, xử lý lỗi toàn cục | §15 / §16 / §17 / §18 tương ứng |
| Đổi tên hoặc gỡ bất kỳ thứ nào ở trên | Mục tương ứng: gạch `~~…~~` + `(bỏ, YYYY-MM-DD)`, gỡ khỏi sơ đồ |

**Không cần cập nhật:** sửa lỗi bên trong hàm, đổi UI/CSS, đổi copy, thêm test, refactor không đổi ranh
giới module/API/DB.

Các bước:
1. Sửa đúng các mục ở bảng trên bằng `Edit`, sửa từng chỗ, không viết lại cả file.
2. Mọi phát biểu mới phải có đường dẫn file thật (vd. `internal/payment/service.go`). Không bịa.
3. **Sơ đồ Mermaid ở §4 phải khớp**: thêm node/cạnh cho thành phần mới, xoá cái đã gỡ.
4. Cập nhật header (`Cập nhật`, `Đồng bộ tới commit`) và thêm 1 dòng vào "Lịch sử thay đổi kiến trúc".
5. Báo user **1 dòng**: `Architecture: <thay đổi> → cập nhật §x, §y`.

---

## Trigger 2 — User chốt quyết định kiến trúc mới (chưa code)

Khi user nói "thêm Redis", "tách service thanh toán", "chuyển sang S3", "dùng queue cho email"...:

1. Ghi vào các mục liên quan với ký hiệu 🔲 và thêm node 🔲 vào sơ đồ §4.
2. Thêm 1 dòng quyết định vào mục cuối: `- YYYY-MM-DD · quyết định: <gì> · lý do: <vì sao> · 🔲`.
3. Đổi kiến trúc **lớn** (thêm/tách service, đổi DB, đổi auth) → hỏi user chốt trước khi code, giống
   Trigger 0 bước 3.
4. Code xong → chạy Trigger 1 để đổi 🔲 thành ✅.

---

## Trigger 3 — Phát hiện tài liệu bị lệch (đầu mỗi task code)

Trước khi bắt đầu task có viết code, kiểm tra nhanh xem từ lần đồng bộ cuối có ai đổi kiến trúc không:

```bash
git diff --stat <commit-trong-header>..HEAD -- \
  'docker-compose*' '**/migrations/**' 'package.json' 'go.mod' 'pyproject.toml' 'requirements*.txt' \
  '.env.example' '.github/workflows/**' 'internal/*' 'src/features/*' 'src/modules/*' 'apps/*'
```

- Không có thay đổi → làm task bình thường.
- Có thay đổi chưa được ghi vào tài liệu → cập nhật theo Trigger 1 **trước** khi làm task mới (thay đổi
  lớn thì báo user rồi mới cập nhật). Không xác định được → đánh dấu ⚠️ ở mục liên quan.
- Đường dẫn trong lệnh trên chỉ là mặc định; dự án có cấu trúc khác → chỉnh theo
  [folder-structure](folder-structure.md).

---

## Quan hệ với roadmap-sync

| | [roadmap-sync](roadmap-sync.md) | architecture-sync |
|---|---|---|
| Trả lời | Làm **gì**, tiến độ tới đâu | Hệ thống **trông thế nào** |
| File | `docs/03-san-pham/roadmap.md` | `docs/02-ky-thuat/architecture.md` |

Một tính năng vừa xong mà vừa đổi kiến trúc → cập nhật **cả hai** trong cùng lượt, mỗi file giữ đúng
phần của nó, không chép nội dung qua lại (roadmap chỉ link sang mục kiến trúc nếu cần).

---

## Anti-patterns

- Code xong service/module mới rồi để "cuối sprint cập nhật tài liệu sau" → tài liệu lệch ngay từ đầu.
- Viết lại cả file kiến trúc mỗi lần cập nhật → mất phần user đã chốt, diff khó review.
- Ghi ✅ cho thứ mới chỉ nằm trong kế hoạch, hoặc ghi thứ không có trong code.
- Thêm service mà quên sửa sơ đồ §4 → sơ đồ nói sai về hệ thống.
- Ghi giá trị thật của secret/biến môi trường vào §14 — chỉ ghi tên biến và mục đích.
- Chạy lại toàn bộ `/achitecture-plan` cho một thay đổi nhỏ → tốn token; chỉ sửa đúng mục (chạy lại
  toàn bộ chỉ khi tài liệu lệch nặng hoặc user yêu cầu).
- Tự di chuyển `ARCHITECTURE.md` có sẵn vào `docs/` khi user chưa đồng ý.

---

## Checklist trước khi kết thúc lượt

- [ ] Task có viết code mà dự án chưa có file kiến trúc → đã chạy Trigger 0 và user đã chốt (hoặc ghi rõ ⚠️ Chưa chốt)?
- [ ] Lượt này có thay đổi nào thuộc bảng Trigger 1 → đã cập nhật đúng mục + sơ đồ §4?
- [ ] User có chốt quyết định kiến trúc mới → đã ghi 🔲 + dòng quyết định?
- [ ] Header đã cập nhật ngày + commit; mục "Lịch sử thay đổi kiến trúc" đã thêm dòng?
- [ ] Tính năng vừa xong → roadmap cũng đã cập nhật (roadmap-sync)?
