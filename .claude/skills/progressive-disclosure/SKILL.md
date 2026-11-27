---
name: progressive-disclosure
description: Thiết kế Skill/tài liệu theo tầng để Claude load context ĐÚNG LÚC cần, giữ context window gọn. Dùng khi viết/refactor một Skill, tách tài liệu dài, quyết định thứ gì đưa vào SKILL.md vs file phụ, hoặc khi user nói "load context theo yêu cầu", "progressive disclosure", "skill quá dài", "tách reference".
---

# Progressive Disclosure — load context theo yêu cầu

> Nguồn: Anthropic Skill authoring best practices (mục *Progressive disclosure patterns*).
> Bản đồ chi tiết 3 pattern + ví dụ đầy đủ: [patterns.md](patterns.md) — chỉ đọc khi cần dựng cấu trúc file thật.

---

## 1. Ý tưởng gốc (1 câu)

Context window là **tài sản chung**. Chỉ **metadata** (`name` + `description`) của mọi Skill được nạp sẵn lúc khởi động; **SKILL.md** đọc khi Skill được kích hoạt; **file phụ** đọc khi task thật sự cần. → Nạp đúng thứ, đúng lúc, không nạp "cho chắc".

```
Startup      → name + description (mọi skill)          ← luôn có, phải cực gọn + đúng
Kích hoạt    → SKILL.md body                            ← đọc 1 lần, mỗi token phải đáng
Khi cần      → patterns.md / reference/*.md / scripts   ← 0 chi phí tới khi đọc
```

---

## 2. 3 tầng — đặt gì ở đâu

| Tầng | Chứa gì | Quy tắc |
|---|---|---|
| **`description`** | *làm gì* + *khi nào dùng* (từ khoá kích hoạt) | Ngôi thứ 3, ≤1024 ký tự. Đây là thứ Claude dùng để chọn giữa 100+ skill → cụ thể, có từ khoá |
| **SKILL.md body** | Overview + thứ **luôn cần** + bảng trỏ file phụ | ≤500 dòng. Như mục lục sách onboarding |
| **File phụ** | Chi tiết theo tình huống, ví dụ dài, API ref, script | Tổ chức theo **domain** để không nạp phần không liên quan |

---

## 3. Quyết định: đưa vào SKILL.md hay tách ra?

Với mỗi khối nội dung, tự hỏi:

1. **Claude đã biết chưa?** Biết rồi → xoá (đừng giải thích PDF là gì, library hoạt động ra sao).
2. **Task nào cũng cần không?** Có → giữ trong SKILL.md. Chỉ đôi khi → tách file phụ.
3. **SKILL.md sắp > 500 dòng?** → tách theo domain.
4. **Nhiều domain rời nhau?** (finance/sales/product) → mỗi domain 1 file, SKILL.md chỉ điều hướng.

---

## 4. Luật cứng khi tách file (hay sai nhất)

- **Reference chỉ 1 cấp từ SKILL.md.** Không lồng SKILL → a.md → b.md → c.md. Claude có thể `head -100` file lồng sâu → đọc dở dang, thiếu thông tin. Mọi file phụ link **thẳng** từ SKILL.md.
- **File phụ > 100 dòng → thêm ToC ở đầu**, để bản xem trước (partial read) vẫn thấy toàn cảnh.
- **Nói rõ execute vs read**: "Run `x.py` để…" (chạy) khác "Xem `x.py` để hiểu thuật toán" (đọc). Script chạy được → 0 token vào context, chỉ output tốn.
- **Path forward-slash** (`reference/guide.md`), tên file mô tả nội dung (`form_validation.md`, không `doc2.md`).

---

## 5. `description` — nơi quyết định skill có được kích hoạt

Đây là 90% giá trị của progressive disclosure: chọn đúng skill = không nạp nhầm context.

- Ngôi **thứ 3**: "Trích xuất text từ PDF…" — KHÔNG "Tôi giúp bạn…", KHÔNG "Bạn có thể…".
- Nêu **cả hai**: *làm gì* + *khi nào/từ khoá kích hoạt*.
- Cụ thể > mơ hồ. `"Helps with documents"` → vô dụng cho việc chọn.

**Tốt:**
```yaml
description: Extract text and tables from PDF files, fill forms, merge documents. Use when working with PDF files or when the user mentions PDFs, forms, or document extraction.
```
**Tệ:** `description: Processes data`

---

## 6. Degrees of freedom — khớp mức chỉ dẫn với độ mong manh

| Mức tự do | Khi nào | Dạng viết |
|---|---|---|
| **Cao** | nhiều cách đúng, tuỳ ngữ cảnh | văn xuôi, để Claude tự quyết |
| **Vừa** | có pattern ưu tiên, chấp nhận biến thể | pseudocode/script có tham số |
| **Thấp** | thao tác mong manh, phải đúng thứ tự | script cố định — "chạy đúng lệnh này, đừng đổi flag" |

Ẩn dụ: cầu hẹp vực hai bên → chỉ dẫn cứng; cánh đồng trống → hướng chung.

---

## 7. Quy trình viết 1 skill (eval-first)

```
- [ ] 1. Chạy task KHÔNG có skill → ghi chỗ Claude fail/thiếu context
- [ ] 2. Viết ≥3 eval phủ đúng các gap đó, đo baseline
- [ ] 3. Viết name + description (đúng ngôi 3, có từ khoá)
- [ ] 4. Viết SKILL.md TỐI THIỂU đủ pass eval — đừng viết thừa
- [ ] 5. Nội dung dài/theo tình huống → tách file phụ 1 cấp, link từ SKILL.md
- [ ] 6. Test với Haiku + Sonnet + Opus (Haiku cần chỉ dẫn rõ hơn Opus)
- [ ] 7. Quan sát Claude điều hướng thật → tinh chỉnh, không đoán
```

---

## 8. Anti-patterns

- Nhồi hết vào SKILL.md "cho tiện" → phình context mỗi lần kích hoạt.
- Reference lồng nhiều cấp → Claude đọc dở dang.
- Preload file dài "cho chắc" → tốn token khi chưa cần (busts cache nếu ở prefix).
- `description` ngôi 1/mơ hồ → skill không được kích hoạt đúng, hoặc kích hoạt nhầm.
- File phụ > 100 dòng không ToC → partial read mất toàn cảnh.
- Không nói rõ execute vs read → Claude nạp cả script vào context thay vì chạy.
- Đưa quá nhiều lựa chọn ("dùng A hoặc B hoặc C…") → cho 1 default + 1 lối thoát.
- Thông tin theo mốc thời gian ("trước 8/2025 thì…") → dùng mục "Old patterns" trong `<details>`.

---

## 9. Áp cho repo này

- Skill mới → `.claude/skills/<name>/SKILL.md` (có frontmatter). `@`-include vào `CLAUDE.md` **chỉ khi** cần always-on; ngược lại để Skill tool tự phát hiện (đây chính là progressive disclosure ở tầng project).
- Reference tra cứu on-demand → `.claude/references/<ten>.md`, link từ skill liên quan, **không** nhồi vào CLAUDE.md.
- Xem thêm ràng buộc repo: [[skill-authoring]].

> Cần cấu trúc file + ví dụ 3 pattern đầy đủ (guide+references / domain / conditional)? → đọc [patterns.md](patterns.md).
