# Failure handling and replay readiness

## Processing boundary

```text
poll → deserialize → validate → side effect → mark processed → commit next offset
                       failure → bounded retry OR durable failure route
                                → wait for delivery success → mark processed
```

Nếu DLQ publish fail: không commit qua record đó; dùng pause/backoff/stop theo contract.
Nếu side effect hoặc DLQ write thành công rồi process crash trước commit, redelivery có thể xảy ra.
Đánh giá idempotency/dedupe key theo operation và source topic/partition/offset hoặc event ID.
Kafka transaction có thể atomicize Kafka outputs + consumed offsets khi dùng đúng API/isolation;
không làm external database/API side effect tự atomic.

## Retry policy

- Transient network/rate-limit có bounded exponential backoff + jitter và overall deadline.
- Permanent schema/validation error có thể đi thẳng failure route, không retry vô ích.
- Cân nhắc ordering: chuyển record sang retry topic có thể làm entity events sau vượt trước.
- Có attempt count, original identity và terminal route; tránh DLQ→source→DLQ loop vô hạn.
- Deserialize failure phải lưu được raw bytes + original headers; payload object có thể chưa tồn tại.

## Failure record contract

Giữ source cluster/topic/partition/offset, original timestamp, event/correlation ID nếu có,
original key/value hoặc durable reference, schema identity/headers, error class/reason,
processing time, retry count và consumer/connector identity.
Stack trace optional và cần redaction. Tránh error metadata đè original headers; dùng namespace.
Retention/encryption/access phải phù hợp data class và investigation/replay deadline.

## Monitoring proof

Tìm alert rules/dashboard/metrics integration và owner/runbook, không chỉ consumer group.
Theo dõi failure rate/ratio, oldest unhandled error, growth, route delivery failures và replay progress.
Không thấy monitoring code trong repo là coverage unknown nếu monitoring được quản lý chỗ khác.

## Replay readiness

Runbook phải chỉ ra selection filter/source identity, validation/fix cần làm, destination,
dedupe/idempotency, rate budget, audit trail, quarantine repeated errors và stop/rollback conditions.
Replay không xóa original trước khi verification. Report phân biệt original processing time với
replay time; đừng thay key/schema/time semantics âm thầm.
Review có thể kiểm tooling/tests, không gửi lại records thật. Với replay execution được yêu cầu,
resolve target/count/filter và side effects trước khi chạy; quyền đọc không tự bao gồm quyền replay.

## Tests nên có

DLQ delivery failure không advance commit; crash sau durable write không gây duplicate side effect;
poison record không chặn progress ngoài contract; retry budget chặn loop; replay dedupe giữ tính đúng.
Fail-fast không DLQ vẫn có thể đạt contract nếu recovery procedure được kiểm chứng.
