# /obsidian — Dùng Obsidian thông minh (10 nguyên tắc)

> Activate: khi user muốn tổ chức Obsidian / hệ thống ghi chú (PKM), xây MOC/template/Dataview,
> hoặc than "ghi note nhiều mà không dùng được".
> Nguồn: Dann Berg — https://dannb.org/blog/2024/obsidian-tips-smart-usage/
> Sơ đồ trực quan: [obsidian-smart-usage-flow.md](../../references/obsidian-smart-usage-flow.md)

---

## Triết lý gốc (đọc trước)

> **Luôn tự hỏi: mình đang "làm việc TRÊN hệ thống ghi chú" hay đang "DÙNG hệ thống để làm việc
> thật"?** Tinh chỉnh hệ thống cho cảm giác productive nhưng không ra kết quả. Ưu tiên "in the
> system" (viết, kết nối, xuất bản) hơn "on the system" (đổi template, sửa cấu trúc).

---

## When to Trigger

- User nói: "tổ chức Obsidian", "hệ thống ghi chú", "PKM", "second brain", "MOC", "Dataview", "note không dùng được"
- Task: thiết kế vault, review note cũ, xây template/MOC, lập thói quen ghi chú

---

## 10 nguyên tắc → hành động

| # | Nguyên tắc | Áp dụng cụ thể |
|---|---|---|
| 1 | **On vs In hệ thống** | Trước mỗi phiên, phân loại: đang chỉnh hệ thống hay làm việc thật. Giới hạn thời gian "chỉnh hệ thống" |
| 2 | **Nghĩ theo hệ thống** | Cấu trúc quanh 3 khối: **MOC** (Map of Content) · **Template** (mẫu note) · **Dataview** (bảng truy vấn động) |
| 3 | **Xây từ hành vi thật** | Quan sát cách bạn làm việc tự nhiên → mới thiết kế hệ thống. KHÔNG dựng hệ thống lý tưởng rồi ép mình theo |
| 4 | **Dùng note mới khó** | Ghi note thì dễ, đa số không xem lại. Chủ động review: weekly summary, Dataview table, mở random note |
| 5 | **Năng suất lên xuống** | Thiết kế hệ thống chịu được start-stop. Ghi lại quy trình để quay lại sau kỳ nghỉ không phải học lại |
| 6 | **Kho tri thức sống** | Note không phải kho lưu trữ. Liên tục refine, sắp xếp lại, thêm link — đừng để nguyên si |
| 7 | **Giao điểm ý tưởng** | Ý tưởng mới sinh ra từ việc nối các khái niệm rời rạc ở nhiều note khác nhau |
| 8 | **Viết là tư duy** | Chính quá trình viết làm rõ suy nghĩ + lộ chỗ hổng. Đừng chờ ý tưởng "đủ chín" mới viết |
| 9 | **Xuất bản dù không ai xem** | Chia sẻ công khai tạo trách nhiệm + hiểu sâu hơn qua kỷ luật xuất bản |
| 10 | **Bắt chước chuyên gia** | Nghiên cứu cách chuyên gia làm việc tương tự → áp chuẩn nghề của họ, thay vì tự phát minh lại |

---

## Workflow đề xuất (vòng lặp)

```
1. CHECK    — On hay In hệ thống? (Tip 1) → ưu tiên "In"
2. OBSERVE  — Quan sát workflow thật của mình (Tip 3)
3. BUILD    — MOC + Template + Dataview, chịu ngắt quãng (Tip 2, 5)
4. CAPTURE  — Ghi note (dễ)
5. USE      — Review định kỳ, note là kho sống (Tip 4, 6)
6. CONNECT  — Link ý tưởng chéo (Tip 7)
7. WRITE    — Viết để tư duy (Tip 8)
8. PUBLISH  — Xuất bản (Tip 9)
9. MIMIC    — Học chuyên gia (Tip 10) → quay lại bước 1
```

---

## 3 khối kỹ thuật cốt lõi (Tip 2)

**MOC — Map of Content** (note tổng hợp link tới các note con):
```markdown
# MOC — <Chủ đề>
## Khái niệm nền
- [[note-a]]
- [[note-b]]
## Đang làm
- [[project-x]]
```

**Template** (Templates core plugin hoặc Templater): mẫu cố định cho từng loại note (daily, meeting, literature note) — giảm ma sát khi ghi.

**Dataview** (community plugin) — bảng động thay vì tự cập nhật thủ công:
```dataview
TABLE status, file.mtime AS "Sửa lần cuối"
FROM #project
WHERE status != "done"
SORT file.mtime DESC
```
→ Dùng chính Dataview để **review** (Tip 4): liệt kê note chưa link, note lâu chưa động tới, note tuần này.

---

## Anti-patterns

- **Tối ưu hệ thống thay vì làm việc** — dấu hiệu #1 của "on the system". Đặt giới hạn thời gian.
- **Dựng hệ thống lý tưởng trước, ép hành vi theo sau** (Tip 3 ngược) → hệ thống bị bỏ hoặc sửa liên tục.
- **Ghi note rồi không bao giờ xem lại** (Tip 4) → note chết, vault thành nghĩa địa.
- **Coi note là kho lưu trữ bất biến** (Tip 6) → mất giá trị kết nối.
- **Chờ ý tưởng hoàn hảo mới viết** (Tip 8) → không bao giờ bắt đầu.
- **Không link note** → không có giao điểm ý tưởng (Tip 7), vault chỉ là folder phẳng.
- **Cài quá nhiều plugin/đổi theme liên tục** → biến thể của "on the system".

---

## Checklist khi audit 1 vault

- [ ] Có MOC cho các chủ đề chính chưa? (Tip 2)
- [ ] Template cho các loại note lặp lại chưa? (Tip 2)
- [ ] Có Dataview/quy trình review định kỳ chưa? (Tip 4)
- [ ] Note cũ có được link + refine không, hay để nguyên? (Tip 6)
- [ ] Có note nào lâu chưa động tới mà nên archive/refine? (Tip 4, 6)
- [ ] Có kênh xuất bản (blog, public note) chưa? (Tip 9)
- [ ] Thời gian "chỉnh hệ thống" có đang lấn "làm việc thật" không? (Tip 1)
