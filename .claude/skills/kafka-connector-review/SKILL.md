---
name: kafka-connector-review
description: Review Kafka Connect source/sink config và task health, converters, SMTs, retries, error tolerance, DLQ và worker overrides. Dùng khi connector FAILED, dữ liệu không chạy hoặc cần kiểm tra Connect config. Không tự deploy, restart, pause hay xóa connector.
license: MIT
metadata:
  source: https://github.com/lensesio/agentic-engineering-for-apache-kafka/tree/8cee08b1681c38c1daef956ce8b3d9c515fde765/skills/kafka-connector-review
---

# Kafka Connector Review

## Workflow

- [ ] Resolve environment, Connect cluster, connector class/version và source hay sink.
- [ ] Lấy connector status + từng task status, config hiệu lực và trace đã che secrets.
- [ ] Đọc [connect-checks.md](references/connect-checks.md), kiểm tra plugin và worker overrides.
- [ ] Nếu có API validate đúng plugin/version, validate config; đọc docs về tác dụng phụ của plugin
  trước khi gọi vì validation có thể thử kết nối tới external system.
- [ ] Đối chiếu source/sink health, offsets/progress, converter/schema và retry/error policy.
- [ ] Đưa patch đề xuất và cách verify; nêu phần chưa có runtime evidence.

RUNNING ở connector không đủ: task có thể FAILED hoặc không tiến triển. PAUSED có thể chủ ý.
Danh sách rỗng có thể do scope/quyền/pagination; không kết luận không có Connect cluster.
MCP không có thì dùng exported config, code/IaC hoặc REST read đã cấu hình.

## Những kết luận cần tránh

- Không áp sink DLQ policy máy móc cho source connector; framework và plugin có error paths riêng.
- `errors.tolerance=none` có thể là lựa chọn fail-fast hợp lệ; không ép chuyển sang `all`.
- `errors.tolerance=all` cần hiểu lỗi nào được tolerate, record bị skip ra sao, alert và replay path.
  Một DLQ không bao phủ tất cả lỗi authentication, infrastructure hay mọi lỗi plugin.
- `tasks.max` là giới hạn; source plugin có thể chỉ hỗ trợ một task. Sink parallelism còn bị chặn
  bởi partitions và downstream capacity.
- StringConverter hợp lệ cho string payload; converter phải khớp wire format thực tế.
- Số SMT nhiều là tín hiệu maintainability, không tự chứng minh lỗi correctness.

## Đầu ra

`Connector/task | Status + progress | Plugin/version | Evidence | Impact | Proposed fix | Verify`

Tách plugin validation errors, runtime failure và improvement opportunities.
Không log full connector config nếu chứa inline secret. Không restart để “thử xem hết lỗi không”.

Ví dụ: “Debezium tasks.max=1 có chậm không?” → xác minh plugin/task model, source lag và
throughput; không mặc định tăng tasks.max lên số partitions.

Đánh giá hành vi: [test-cases.md](references/test-cases.md).
