# Docs Placement — Mọi file .md phải nằm đúng chỗ trong `docs/`

> **Level:** MANDATORY.
> **Rule:** Khi AI tạo bất kỳ file `.md` nào cho dự án (report, plan, spec, guide, note, analysis,
> design doc...) → **PHẢI** đặt trong thư mục `docs/` ở gốc dự án, vào đúng **nhóm con** tương ứng.
> **Cấm** vứt file `.md` rải rác khắp nơi (cạnh code, ở root, trong thư mục ngẫu nhiên).

---

## Cấu trúc chuẩn — `docs/` ở gốc dự án

```
docs/                        # 1 docs/ DUY NHẤT ở gốc dự án (không tạo docs/ con rải rác)
├── README.md                # index GỐC: liệt kê 7 nhóm + trỏ tới README của từng nhóm
├── 01-tong-quan/            # overview: mục tiêu, phạm vi, kiến trúc tổng, roadmap
│   ├── README.md            #   index RIÊNG của nhóm: liệt kê mọi doc TRONG nhóm này
│   └── *.md
├── 02-ky-thuat/            # technical: API, DB, tech decision, integration, ARCHITECTURE
│   ├── README.md
│   └── *.md
├── 03-san-pham/           # product: PRD, spec, user story, feature, business case
│   ├── README.md
│   └── *.md
├── 04-van-hanh/           # operations: deploy, runbook, incident, backup, monitoring
│   ├── README.md
│   └── *.md
├── 05-mau/                # mẫu / templates: doc mẫu, form, checklist tái sử dụng
│   ├── README.md
│   └── *.md
├── 06-design/             # design: UI/UX, wireframe, design system, flow, diagram
│   ├── README.md
│   └── *.md
└── 99-ghi-chu/            # notes: nháp, ghi chú nhanh, meeting, lặt vặt chưa phân loại
    ├── README.md
    └── *.md
```

> Nhóm con dùng **prefix số** (`01-`, `02-`... `99-`) để sort ổn định. `99-ghi-chu` luôn cuối.
> Đây là bộ nhóm mặc định — nếu dự án đã có `docs/` với nhóm khác thì **theo nhóm hiện có**, không
> tự đổi tên.

### Hai tầng index (bắt buộc cả hai)

- **`docs/README.md` (gốc)** — index tổng: liệt kê 7 nhóm, mỗi nhóm 1 dòng mô tả + link tới
  `NN-ten-nhom/README.md`. Chỉ trỏ nhóm, KHÔNG liệt kê từng doc lẻ ở đây.
- **`docs/NN-.../README.md` (riêng mỗi nhóm)** — index của **chỉ** nhóm đó: liệt kê mọi file `.md`
  nằm trong nhóm, mỗi file 1 dòng `- [Tên](file.md) — mô tả 1 câu`.

> Chỉ có **một** `docs/` ở gốc. KHÔNG tạo `docs/` bên trong `src/`, module con, hay nơi khác. Mỗi
> **nhóm** trong `docs/` mới có README riêng — không phải mỗi thư mục code có `docs/` riêng.

---

## Quyết định: file này vào nhóm nào?

| Loại nội dung .md | Nhóm |
|---|---|
| Tổng quan dự án, mục tiêu, kiến trúc tổng, roadmap, README con | `01-tong-quan/` |
| API spec, schema DB, quyết định kỹ thuật, integration, ARCHITECTURE.md, security | `02-ky-thuat/` |
| PRD, spec tính năng, user story, business case, requirement | `03-san-pham/` |
| Hướng dẫn deploy, runbook sự cố, backup, CI/CD, monitoring, vận hành | `04-van-hanh/` |
| Template / doc mẫu / checklist tái dùng | `05-mau/` |
| UI/UX, wireframe, design system, sơ đồ, user flow | `06-design/` |
| Nháp, ghi chú nhanh, biên bản họp, chưa rõ phân loại | `99-ghi-chu/` |

> Không chắc → hỏi user 1 câu ngắn nhóm nào; nếu vẫn không rõ → `99-ghi-chu/`, KHÔNG để ở root.

---

## Naming file trong docs

- **kebab-case**, có ý nghĩa: `payment-webhook-flow.md`, `q3-onboarding-spec.md`.
- Không dấu tiếng Việt, không khoảng trắng trong tên file.
- Có yếu tố thời gian → prefix ISO date: `2026-09-23-incident-db-down.md`.
- Không đặt tên chung chung vô nghĩa: `note.md`, `doc.md`, `new.md`, `untitled.md`.

---

## NGOẠI LỆ — KHÔNG ép vào `docs/`

Những file `.md` sau **giữ nguyên vị trí**, tuyệt đối không di chuyển vào `docs/`:

- `README.md` ở **gốc dự án** (và README của từng package/module — thuộc về code, đặt cạnh code).
- `CLAUDE.md`, `CLAUDE.local.md`.
- Toàn bộ `.claude/**` — skills (`SKILL.md`), rules, commands, references, agents, plans. Đây là
  **instruction files**, đặt sai chỗ là hỏng cơ chế nạp context.
- File convention của tool/community ở gốc: `LICENSE.md`, `CHANGELOG.md`, `CONTRIBUTING.md`,
  `CODE_OF_CONDUCT.md`, `SECURITY.md`.
- File `.md` mà một tool/framework yêu cầu ở path cố định (vd docs site generator).

> Nghi ngờ 1 file có phải instruction/convention-fixed không → **giữ nguyên chỗ cũ + hỏi user**,
> không tự chuyển.

---

## Quy trình khi AI tạo 1 file .md mới

1. Nội dung này có phải diễn giải/report/spec/note cho **con người đọc** không? Nếu chỉ là
   docstring/README-cạnh-code → không thuộc rule này.
2. Có rơi vào **Ngoại lệ** ở trên không? → giữ nguyên chỗ quy định.
3. Còn lại → chọn nhóm theo bảng → tạo tại `docs/<nhóm>/<kebab-name>.md`.
4. `docs/` (gốc) hoặc nhóm con chưa tồn tại → **tạo mới thư mục** rồi mới đặt file.
5. Cập nhật **index của nhóm** `docs/NN-.../README.md`: thêm dòng
   `- [Tên](file.md) — mô tả 1 câu`. Chưa có README nhóm → tạo mới (tiêu đề nhóm + danh sách).
6. Nếu vừa **tạo nhóm mới** → thêm 1 dòng trỏ nhóm vào **`docs/README.md` gốc**. Chưa có
   `docs/README.md` gốc → tạo với danh sách 7 nhóm.
7. Báo user đúng 1 dòng: đã đặt file ở đâu.

---

## Anti-patterns

- Tạo `.md` ở gốc dự án (ngoài các file ngoại lệ) → rác root, khó tìm.
- Rải `.md` cạnh file code (`src/foo/notes.md`, `internal/plan.md`) → phân mảnh, không ai thấy.
- Bịa nhóm mới mỗi lần tạo file → `docs/random/`, `docs/temp/`, `docs/misc2/`.
- Chuyển nhầm file trong `.claude/` hoặc README-cạnh-code vào `docs/` → phá cơ chế / mất ngữ cảnh.
- Tên file vô nghĩa (`note.md`, `untitled.md`) → không tra được.
- Tạo nhiều `docs/` rải rác (trong `src/`, từng module) → phải gom về **1** `docs/` ở gốc.
- Tạo file xong quên cập nhật index nhóm (`docs/NN-.../README.md`) và index gốc khi thêm nhóm mới.
- Tự ý gom/di chuyển hàng loạt doc cũ đang nằm rải rác khi user **không** yêu cầu — chỉ áp rule cho
  file **mới tạo**; dọn doc cũ là một việc riêng, cần user duyệt.

---

## Checklist trước khi ghi 1 file .md

- [ ] Không phải file ngoại lệ (README gốc, CLAUDE.md, `.claude/**`, LICENSE/CHANGELOG...)?
- [ ] Đã chọn đúng nhóm `docs/NN-.../` theo bảng?
- [ ] Tên kebab-case có nghĩa, không dấu, không khoảng trắng?
- [ ] Chỉ có 1 `docs/` ở gốc (không tạo `docs/` con trong src/module)?
- [ ] Đã tạo thư mục `docs/`/nhóm con nếu chưa có?
- [ ] Đã thêm dòng index vào README **của nhóm** (`docs/NN-.../README.md`)?
- [ ] Nếu tạo nhóm mới: đã thêm nhóm vào `docs/README.md` **gốc**?
