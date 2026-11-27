# Sources and adaptation

## Provenance

- Upstream: [lensesio/agentic-engineering-for-apache-kafka](https://github.com/lensesio/agentic-engineering-for-apache-kafka).
- Snapshot commit: `8cee08b1681c38c1daef956ce8b3d9c515fde765`.
- Original license: MIT, Copyright (c) 2026 Lenses.io; full notice in each skill's `LICENSE`.
- Original skill metadata credits Tun Shwe and Michael Drogalis. This suite is a local adaptation,
  not an official Lenses release or evidence of endorsement.

## Capability mapping

Giữ tên 10 skills upstream để migration dễ: topic-audit, consumer-lag, perf-review, schema-review,
security-audit, connector-review, dlq-review, python-client, shadowtraffic, shadowtraffic-java,
tất cả có prefix `kafka-`. Thêm `kafka-engineering` làm router cho yêu cầu xuyên nhiều mảng.

Instructions được viết lại gọn theo progressive disclosure, có Vietnamese triggers và reference
theo domain. Không import nguyên repository, plugin manifests hoặc runtime scaffolds của upstream.
Mỗi capability có test scenarios tương ứng, không giữ các target “90% trigger” hay “zero failed calls”
như kết quả đã đo.

## Deliberate changes

- Loại hard gate bắt xác nhận trước mọi scaffold; giữ hỏi khi ambiguity làm sai target/contract.
- MCP-optional thực tế: khám phá tool có sẵn, hỗ trợ static/supplied evidence, ghi coverage unknown.
- Lag cần time series; phân biệt commit progress, offset units, retention loss và metric discontinuity.
- Topic rules theo workload/SLO: compaction keys không đòi key schema; no group chưa chứng minh orphan.
- Client config theo library/version; idempotence không tự bằng end-to-end exactly-once.
- Schema resolution phân biệt format và reader/writer direction, không dùng một matrix chung.
- Kafka Connect phân biệt source/sink và framework/plugin error paths; fail-fast có thể hợp lệ.
- DLQ checks dựa durable delivery/commit boundary; monitoring không cần consumer group.
- Python giữ runtime/package manager/format hiện có, không ép JSON Schema, uv hoặc always-async consumer.
- ShadowTraffic finite defaults, schema-first generators, platform-aware network và honest lint status.
- Java tests có advertised internal listener, Registry seeding, bounded waits và application assertions.

## Primary references

- [Kafka topic configs](https://kafka.apache.org/41/configuration/topic-configs/).
- [Kafka producer configs](https://kafka.apache.org/41/configuration/producer-configs/).
- [Confluent schema evolution](https://docs.confluent.io/platform/current/schema-registry/fundamentals/schema-evolution.html).
- [Confluent Python API](https://docs.confluent.io/platform/current/clients/confluent-kafka-python/html/index.html).
- [Kafka Connect user guide](https://docs.confluent.io/platform/current/connect/userguide.html).
- [ShadowTraffic Kafka connection](https://docs.shadowtraffic.io/connections/kafka/).
- [Testcontainers Kafka](https://java.testcontainers.org/modules/kafka/).

Đây là điểm tra cứu, không pin runtime version cho project người dùng. Khi generate/change code,
kiểm tra installed/locked version và tài liệu tương ứng; không mặc định URL `current` là cùng version.
