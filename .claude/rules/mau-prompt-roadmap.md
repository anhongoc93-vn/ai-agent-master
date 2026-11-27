# Mẫu prompt: dựng roadmap tự cập nhật

Dùng cho dự án có `docs/03-san-pham/` (gồm `roadmap.md` và `changelog.md`).
Chạy lần lượt 3 prompt dưới đây trong Claude Code.

## Prompt 1 - Tạo quy tắc tự cập nhật roadmap

```
Tạo file .claude/rules/docs/roadmap-sync.md. Nội dung: mỗi khi code xong (đã chạy thử) một tính năng có trong docs/03-san-pham/roadmap.md thì cập nhật roadmap đó. Nếu tôi yêu cầu tính năng mới thì thêm vào roadmap với mã mới. Ra phiên bản mới thì cập nhật cả changelog.md. Không đổi mã đã cấp, không đánh ✅ khi chưa chạy thử.
```

## Prompt 2 - Sắp xếp lại roadmap cho dễ đọc

```
Sắp xếp lại docs/03-san-pham/roadmap.md cho dễ đọc, dễ theo dõi nhất. Giữ đủ nội dung, gồm 5 mục:
1. Bảng tiến độ theo module (User/Admin): trạng thái + phần còn lại.
2. Việc còn lại, chia 4 nhóm: làm được ngay / tính năng mới (mã N) / cần tài khoản bên ngoài / hệ thống lớn.
   Mã M<số module> cho việc thuộc module có sẵn, N<số> cho tính năng mới.
3. Thứ tự ưu tiên tiếp theo (chỉ việc chưa xong).
4. Cách thêm tính năng mới + mã N tiếp theo.
5. Đã xong, theo từng module.
Header ghi ngày cập nhật, phiên bản mới nhất, ký hiệu ✅🟡⬜.
Sửa dòng mô tả roadmap trong docs/README.md cho khớp.
```

## Prompt 3 - Thêm link để bấm nhảy tới từng mục

```
Thêm link trong roadmap.md: bấm số module ở mục 1 thì nhảy tới phần "Đã xong" của module đó. Bấm mã M/N thì nhảy tới dòng việc còn lại.
Dùng <a id="..."></a> đặt ở ô mã và trước tiêu đề mỗi module. Thêm mục lục ở đầu file. Mục 5 không dùng <details> (thu gọn thì link không nhảy vào được).
Cập nhật roadmap-sync.md: mỗi dòng mới phải có link, xoá dòng thì sửa link trỏ tới nó. Kiểm tra lại không còn link hỏng.
```

## Dùng hằng ngày (sau khi đã có quy tắc)

- Thêm tính năng: `Thêm tính năng <mô tả> vào roadmap`
- Code xong: `Đã xong <mã>, cập nhật roadmap` (thường Claude tự làm theo quy tắc)
