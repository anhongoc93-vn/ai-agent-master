---
name: kafka-dlq-review
description: Review retry, poison-record handling và dead letter queue trong Kafka consumer hoặc Kafka Connect. Kiểm tra routing, metadata, commit ordering, monitoring và replay readiness khi record lỗi hoặc cần đánh giá DLQ. Không tự replay message hay reset offsets.
license: MIT
metadata:
  source: https://github.com/lensesio/agentic-engineering-for-apache-kafka/tree/8cee08b1681c38c1daef956ce8b3d9c515fde765/skills/kafka-dlq-review
---

# Kafka DLQ Review

## Workflow

- [ ] Trace source topic → consumer/connector → retry → failure sink; tìm theo config/code trước tên topic.
- [ ] Phân loại retry topic, DLQ, audit topic và intentional fail-fast; không coi mọi `*.retry` là DLQ.
- [ ] Đọc [reliability.md](references/reliability.md), kiểm tra delivery acknowledgment và offset boundary.
- [ ] Xác minh failure storage, retention, metadata, security và alert ownership bằng nguồn có sẵn.
- [ ] Review replay tooling/runbook: chọn records, dedupe, rate limit, audit trail và cách dừng.
- [ ] Báo gaps có bằng chứng, failure modes và phép thử cần thiết; audit không thực hiện replay.

Có thể làm static review khi không có Kafka MCP. Nếu cần sample, giới hạn số records, che PII,
giữ headers và raw bytes khi deserialization chính là lỗi. Đọc sample không được commit/reset group.

## Invariant

- Không commit qua failed record trước khi side effect hoặc DLQ delivery đã thành công theo contract.
  DLQ publish failure cần giữ khả năng retry; không catch exception rồi commit mất record.
- Retry transient failures có budget/backoff; permanent validation failures có thể route thẳng DLQ.
- Kafka offset + DLQ write không tự atomic ngoài transaction; phải nêu duplicate window và dedupe.
- Không có DLQ consumer không chứng minh không có monitoring: metrics/alerts có thể không consume.
- Không bắt buộc mọi consumer có DLQ; fail-fast có recovery procedure có thể phù hợp.
- Compaction có thể xóa lịch sử lỗi cùng key; chỉ chọn khi mục tiêu là latest failure state.

## Đầu ra

`Pipeline | Failure class | Storage/routing | Delivery/commit proof | Alerts | Replay | Gap + impact`

Đánh giá từng control là `verified`, `missing`, `unknown` hoặc `not applicable`.
Phân biệt “chưa có evidence monitoring” với “đã xác minh không có monitoring”.

Ví dụ: “Consumer catch lỗi và send DLQ rồi commit” → kiểm tra delivery future/callback thực sự
thành công trước commit; enqueue thành công chưa phải broker acknowledgment.

Đánh giá hành vi: [test-cases.md](references/test-cases.md).
