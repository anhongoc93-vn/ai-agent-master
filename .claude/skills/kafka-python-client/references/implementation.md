# Python Kafka implementation contract

## Discover trước generate

Đọc Python/client version từ dependency + lockfile. Xác minh API import/signature trên installed
package hoặc official docs đúng version; async APIs và serializers có thể khác giữa releases.
Lấy schema nguyên bản cùng references/subject strategy; không paraphrase rồi gọi “registry schema”.
Không tự tạo schema, topic hoặc chọn plain JSON chỉ vì registry lookup thất bại.

## Producer lifecycle

Reuse producer trong process/framework lifespan; bound local queue và overall delivery time.
Serialize key/value đúng wire contract; gắn entity key khi contract đòi per-key ordering.
Xử lý enqueue backpressure và delivery failure riêng. Với sync API cần service callbacks qua poll/flush
theo API contract. Shutdown flush có timeout và kiểm số messages còn chưa được giao.
Idempotence không loại application duplicates do retry qua process restart hoặc outbox resend.

## Consumer processing

Baseline sync worker với `confluent_kafka.Consumer` là lựa chọn hợp lệ khi không cần async runtime.
Khi cần manual commit: `enable.auto.commit=false`; kiểm tra `enable.auto.offset.store` và commit
API để không vô tình store/commit records mới poll nhưng chưa xử lý. `commit(message=msg)` dùng
next offset theo wrapper semantics; đừng tự cộng hai lần. Chỉ dùng API config được client hỗ trợ.

```text
poll with bounded timeout
if control/error: classify (EOF != business record), handle by policy
deserialize/validate
try process idempotently
on permanent failure: durable DLQ route + await acknowledgment, or stop per contract
on transient failure: bounded retry/backoff without advancing failed offset
commit only contiguous completed progress per partition
on revoke/shutdown: stop scheduling, bound drain, reconcile assignments, close consumer
```

Thread ownership và rebalance callbacks phải theo client API; không gọi consumer tùy ý từ mọi
worker thread. Với async, không tự wrap API bằng `await` nếu nó không awaitable; dùng supported
async client hoặc dedicated worker/thread bridge có cancellation/backpressure rõ.

## Schema/security

Confluent serializers tạo wire framing khác `json.dumps().encode()`; custom headers không thay thế
framing mà existing consumers mong đợi. Key có thể string trong khi value Avro/Protobuf/JSON Schema.
Protobuf cần generated descriptors/code phù hợp schema references; không dùng JSON serializer thay.
Không tự register schema trên startup. Chọn explicit schema/version hoặc lookup policy phù hợp
để “latest” không âm thầm đổi contract đang chạy.
Env example chỉ placeholder/reference, không copy credentials từ discovered config vào file tracked.

## Minimum meaningful tests

1. Delivery error được propagate/report; queue-full không mất record âm thầm; shutdown bounded.
2. Handler failure và DLQ delivery failure không commit qua record lỗi.
3. Crash/redelivery được xử lý idempotently ở business side effect; concurrent completion không skip gaps.
4. Serialization round trip với actual format/library; schema violation có behavior rõ.
5. Signal/cancellation đóng lifecycle; event loop không chạy blocking calls trong async integration.

Unit mocks chứng minh application contract, không chứng minh broker compatibility. Integration test
dùng isolated topic/group, actual serializer và consumer; tránh assert “exactly once” chỉ từ một happy path.
Chỉ nói end-to-end chạy được sau khi đã chạy với broker + dependencies thật trong scope cho phép.

[Confluent Python API](https://docs.confluent.io/platform/current/clients/confluent-kafka-python/html/index.html)
là nguồn kiểm API; không mặc định current docs khớp locked version của project.
