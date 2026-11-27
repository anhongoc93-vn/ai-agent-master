---
name: kafka-perf-review
description: Review và tuning hiệu năng Kafka producer/consumer dựa trên client library, version, throughput và latency SLO. Dùng khi batching, compression, poll loop, backpressure hoặc producer chậm cần phân tích. Không thay thế consumer lag incident diagnosis hay cluster capacity planning.
license: MIT
metadata:
  source: https://github.com/lensesio/agentic-engineering-for-apache-kafka/tree/8cee08b1681c38c1daef956ce8b3d9c515fde765/skills/kafka-perf-review
---

# Kafka Performance Review

## Workflow

- [ ] Xác định client/library + version, runtime, broker version, workload, ordering/delivery contract và SLO.
- [ ] Tìm effective config qua code, env, framework defaults và deployment overrides.
- [ ] Đọc [tuning.md](references/tuning.md); trace produce → delivery và poll → process → commit.
- [ ] Đối chiếu batch size, queue/GC, record sizes, partition skew, retry/error và downstream metrics.
- [ ] Đề xuất thay đổi nhỏ có benchmark, guardrail SLO, verification và rollback.

Tìm trên cấu trúc repo thực tế thay vì mặc định chỉ `src/`. Dùng MCP/CLI đã có để so sánh config
topic/broker với client; không suy ra client config chỉ từ broker config. Không có metrics thì
đưa hypothesis/benchmark plan, không dự đoán phần trăm throughput tăng.

## Các invariant

- Property names, defaults và semantics khác giữa Java, librdkafka, kafka-python, Go clients.
  Kiểm tra tài liệu đúng phiên bản; thiếu explicit property chưa đủ chứng minh config sai.
- Idempotent producer ngăn duplicate do retries trong phạm vi producer protocol; end-to-end
  exactly-once cần transaction hoặc idempotent side effects và ranh giới xử lý rõ.
- Không giảm `acks` hoặc durability để tăng throughput mà không nêu tác động tới delivery contract.
- `flush()` mỗi message hoặc chờ từng delivery có thể là bottleneck, nhưng có thể đúng cho use case
  ít message cần confirm. So với SLO trước khi gắn finding.
- Batching/compression đổi CPU, memory và latency; không có universal “best config”.
- Consumer tăng batch có thể vượt poll interval; worker concurrency cần commit watermark theo partition.

## Đầu ra

`file:line/resource | Effective value/source | Observed symptom | Proposed value | Trade-off | Measurement`

Tách correctness blockers khỏi performance opportunities. Dùng baseline/candidate cùng dataset,
độ dài run và load profile; theo dõi p95/p99 latency, errors, lag, throughput và tài nguyên.
Chỉ gọi improvement khi số liệu chứng minh. Không chạy load lên shared cluster ngoài phạm vi cho phép.

Ví dụ: “Review Python Kafka configs” → nhận diện `confluent-kafka` từ lockfile, kiểm tra librdkafka
support rồi mới đưa property; không khuyến nghị Java-only `max.poll.records`.

Đánh giá hành vi: [test-cases.md](references/test-cases.md).
