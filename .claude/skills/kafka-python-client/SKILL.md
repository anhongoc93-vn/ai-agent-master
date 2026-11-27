---
name: kafka-python-client
description: Tạo hoặc tích hợp Python Kafka producer/consumer bằng confluent-kafka, với serializer đúng wire format, delivery handling, manual commits, shutdown và tests. Dùng khi thêm Kafka vào Python/FastAPI hoặc dựng client mới. Không dùng cho Connect config hay client ngôn ngữ khác.
license: MIT
metadata:
  source: https://github.com/lensesio/agentic-engineering-for-apache-kafka/tree/8cee08b1681c38c1daef956ce8b3d9c515fde765/skills/kafka-python-client
---

# Kafka Python Client

## Workflow

- [ ] Đọc project, Python/client version, dependency manager, sync/async runtime và delivery contract.
- [ ] Discover topic, partitions, key/value wire format, subjects/references, auth và endpoints từ
  config hoặc Kafka MCP có thật. Nhiều target khớp thì hỏi; thiếu live access vẫn tạo draft với placeholder rõ.
- [ ] Đọc [implementation.md](references/implementation.md); chọn API được version hiện tại hỗ trợ.
- [ ] Tạo/tích hợp producer hoặc consumer đúng phạm vi yêu cầu, lifecycle và serializer của project.
- [ ] Viết và chạy tests hành vi; khi có local Kafka được cho phép thì kiểm tra integration riêng.
- [ ] Bàn giao files, lệnh run/test, delivery semantics, assumptions và checks chưa chạy.

Yêu cầu tạo client đã cho phép tạo code/config liên quan; không có hard confirmation gate cho
mọi file. Hỏi khi thiếu thông tin ảnh hưởng correctness, không hỏi lại giá trị đã có trong repo/MCP.
Đọc cluster không cho phép tự publish records/register schema vào cluster thật.

## Thiết kế cần giữ

- Reuse producer theo lifecycle process/framework; delivery callback/future phải được xử lý.
- Đặt idempotence/acks theo durable contract; validate tương thích của config thay vì lấy default Java.
- Phân biệt serialized bytes có Confluent framing với plain JSON. Không tự chọn JSON Schema nếu
  topic đang dùng Avro/Protobuf; missing subject không có nghĩa plain JSON.
- Consumer xử lý side effects thành công rồi commit next offset; tắt auto commit khi cần manual control.
  Với concurrent workers, chỉ advance contiguous completed offsets theo partition.
- Stable group ID cho service; group ngẫu nhiên chỉ cho isolated test hoặc chủ ý đọc độc lập.
- Sync worker dùng sync Consumer hợp lệ. Async service dùng API async được hỗ trợ hoặc worker thread
  có ranh giới rõ; không gọi blocking poll/flush/registry I/O trong event loop.
- Shutdown có timeout, flush pending deliveries, đóng consumer và báo undelivered messages.
- Schema publication là deployment step riêng nếu contract yêu cầu; không tự đăng ký trong startup.

## Scope và kiểm tra

Giữ cấu trúc/package manager hiện tại. Project mới có thể dùng `uv` + `pyproject.toml`, nhưng không
chuyển project Poetry/pip sang uv ngoài yêu cầu. Chỉ thêm dependencies thật sự cần, pin/lock theo repo.
Không copy template chưa kiểm API version. Không sửa assertion để che lỗi implementation;
nếu test sai contract thì sửa cả test và lý do minh bạch.

Ví dụ: “Thêm producer vào FastAPI” → reuse lifespan, xác minh hỗ trợ async trong installed client,
hook shutdown và test delivery error; không tạo thêm consumer nếu người dùng không cần.

Đánh giá hành vi: [test-cases.md](references/test-cases.md).
