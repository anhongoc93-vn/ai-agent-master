# Skill Authoring — cách viết SKILL.md / command / reference cho repo này

> Chưng cất từ hướng dẫn chính thức của Claude về Agent Skills. Áp cho mọi skill mới trong
> `.claude/skills/`, mọi command trong `.claude/commands/`, mọi reference trong `.claude/references/`.
> Nguyên tắc gốc: **context là tài sản chung — mỗi token phải đáng giá.**

---

## 1. Frontmatter (bắt buộc cho skill dùng qua Skill tool)

```yaml
---
name: ten-skill                    # ≤64 ký tự, chỉ chữ thường + số + gạch nối
description: <làm gì> + <KHI NÀO dùng, từ khoá kích hoạt>   # ≤1024 ký tự, ngôi thứ 3
---
```

- **`name`**: lowercase-hyphen. **CẤM chứa "claude" hoặc "anthropic"** (từ khoá reserved). Ưu tiên
  dạng động từ-ing hoặc động từ ngắn: `processing-pdfs`, `create-auth`, `diagram-design`.
- **`description`** quyết định việc Claude có chọn đúng skill giữa 100+ skill hay không. Phải:
  - Viết **ngôi thứ ba**: "Tạo sơ đồ...", KHÔNG "Tôi giúp bạn...", KHÔNG "Bạn có thể...".
  - Nêu **cả hai**: *làm gì* + *khi nào dùng* (từ khoá, ngữ cảnh, trigger cụ thể).
  - Cụ thể, có từ khoá. Tránh mơ hồ ("giúp xử lý tài liệu", "làm việc với dữ liệu").

> Skill nạp qua `@`-include trong `CLAUDE.md` (always-on) không bắt buộc frontmatter, nhưng nếu muốn
> nó **được phát hiện như một Skill** (gọi bằng `/ten`) thì cần `name` + `description`.

---

## 2. Progressive disclosure — SKILL.md là mục lục, không phải bách khoa

- **Thân SKILL.md ≤ 500 dòng.** Vượt → tách nội dung chi tiết ra file con, SKILL.md chỉ trỏ tới.
- Metadata (name + description) của **mọi** skill được nạp sẵn lúc khởi động; SKILL.md chỉ nạp khi
  skill được kích hoạt; file con chỉ nạp khi thật sự cần. Vậy nên:
  - Để thứ luôn cần trong SKILL.md; thứ theo tình huống ở reference file.
  - Tổ chức reference theo **domain** để không nạp phần không liên quan.
- **Reference chỉ 1 cấp** từ SKILL.md. Đừng nested (SKILL → a.md → b.md → c.md) — Claude có thể đọc
  dở dang (head -100) file lồng sâu. Mọi file con link thẳng từ SKILL.md.
- File reference > 100 dòng → **thêm mục lục (ToC)** ở đầu để Claude thấy toàn cảnh khi đọc một phần.

---

## 3. Viết cho gọn & rõ

- **Đừng giải thích thứ Claude đã biết.** Thử thách từng đoạn: "Claude có thực sự cần cái này không?".
- **Thuật ngữ nhất quán**: chọn một từ và dùng xuyên suốt (đừng lẫn "endpoint / URL / route / path").
- **Không thông tin theo mốc thời gian** ("trước tháng 8/2025 thì..."). Dùng mục "Old patterns" gấp
  trong `<details>` cho thứ đã lỗi thời.
- **Đừng đưa quá nhiều lựa chọn.** Cho một mặc định + một "lối thoát": *"Dùng X. Nếu Y thì dùng Z."*.
- **Ví dụ cụ thể** (input→output) truyền đạt phong cách tốt hơn mô tả trừu tượng.

---

## 4. "Degrees of freedom" — khớp mức chỉ dẫn với độ mong manh của việc

| Mức tự do | Khi nào | Dạng chỉ dẫn |
|---|---|---|
| **Cao** | nhiều cách đúng, phụ thuộc ngữ cảnh | hướng dẫn văn xuôi, để Claude tự quyết |
| **Vừa** | có pattern ưu tiên, biến thể chấp nhận được | pseudocode / script có tham số |
| **Thấp** | thao tác mong manh, phải đúng thứ tự, hậu quả lớn | script cố định, "chạy đúng lệnh này, đừng đổi flag" |

Ẩn dụ: cầu hẹp vực hai bên → chỉ dẫn cứng; cánh đồng trống → hướng chung.

---

## 5. Workflow phức tạp → checklist + feedback loop

- Việc nhiều bước → cho **checklist copy-được** để Claude tick tiến độ, tránh bỏ bước.
- **Feedback loop**: chạy validator → sửa lỗi → lặp. Với thao tác rủi ro (batch, phá huỷ), thêm bước
  tạo **plan trung gian có thể kiểm** (plan → validate → execute → verify).

---

## 6. Script đi kèm (nếu có code)

- **Giải quyết, đừng đẩy về Claude**: script tự xử lý lỗi (file thiếu → tạo mặc định), không "cứ fail
  cho Claude tự lo".
- Không "hằng số ma" (`TIMEOUT=47` — vì sao 47?). Mọi giá trị phải tự giải thích.
- Nói rõ **execute** hay **read**: "Run `x.py` để..." vs "Xem `x.py` để hiểu thuật toán".
- Path luôn **forward slash** (`scripts/x.py`), kể cả Windows. Liệt kê package cần cài (đừng giả định
  đã có). MCP tool dùng **tên đầy đủ** `Server:tool`.

---

## 7. Phát triển bằng eval, không bằng phỏng đoán

1. Chạy task **không có skill** → ghi lại chỗ Claude fail/thiếu ngữ cảnh.
2. Viết **≥3 eval** phủ đúng các gap đó; đo baseline.
3. Viết **tối thiểu đủ** để pass eval — đừng viết thừa cho tình huống chưa chắc xảy ra.
4. Lặp: quan sát Claude dùng skill thật (đọc file theo thứ tự nào? bỏ qua file nào? bám sai chỗ nào?)
   → tinh chỉnh `name`/`description`/cấu trúc theo hành vi quan sát được, không theo giả định.

---

## Checklist trước khi giao một skill

**Chất lượng lõi**
- [ ] `description` ngôi 3, cụ thể, nêu cả *làm gì* + *khi nào* (từ khoá kích hoạt)
- [ ] `name` lowercase-hyphen ≤64, không chứa "claude"/"anthropic"
- [ ] Thân SKILL.md ≤ 500 dòng; chi tiết dài đẩy sang reference file
- [ ] Reference chỉ 1 cấp; file >100 dòng có ToC
- [ ] Không thông tin theo thời gian; thuật ngữ nhất quán; ví dụ cụ thể
- [ ] Không đưa quá nhiều lựa chọn — có mặc định rõ

**Code/script (nếu có)**
- [ ] Script tự xử lý lỗi, không hằng số ma, path forward-slash
- [ ] Nói rõ execute vs read; liệt kê dependency; MCP tool tên đầy đủ
- [ ] Có bước validate/verify cho thao tác quan trọng

**Context hygiene (đặc thù repo này)**
- [ ] Cân nhắc kỹ trước khi `@`-include vào `CLAUDE.md` — nó nạp **luôn luôn**, tốn context vĩnh viễn.
      Thứ chỉ dùng theo tình huống nên để Skill tool tự phát hiện, KHÔNG @-include.
- [ ] File explainer/demo/artifact (`*-flow.md`, `*-demo.md`, báo cáo) không đăng ký vào CLAUDE.md.

---

## Áp cho repo này

- **Skill mới** → đặt tại `.claude/skills/<name>/SKILL.md` (có frontmatter), đăng ký `@`-include vào
  `CLAUDE.md` **chỉ khi** cần always-on; ngược lại để Skill tool phát hiện.
- **Command** (`/ten`) → `.claude/commands/<ten>.md`.
- **Reference** (tri thức tra cứu on-demand) → `.claude/references/<ten>.md`, link từ skill/command
  liên quan, không nhồi hết vào CLAUDE.md.
