---
name: kafka-shadowtraffic
description: Tạo ShadowTraffic config và Docker run instructions để sinh synthetic Kafka events đúng key/value schema, serializer và throughput budget. Dùng khi seed topic, fake Kafka data hoặc dựng load fixture. Không tự chạy data generation trên cluster thật khi yêu cầu chỉ tạo config.
license: MIT
metadata:
  source: https://github.com/lensesio/agentic-engineering-for-apache-kafka/tree/8cee08b1681c38c1daef956ce8b3d9c515fde765/skills/kafka-shadowtraffic
---

# Kafka ShadowTraffic

## Workflow

- [ ] Resolve target/topic, schema format cho key và value riêng, subject strategy và runtime network.
- [ ] Discover bằng MCP/API thật hoặc schema/config người dùng cung cấp; thiếu schema không được tự đoán format.
- [ ] Đọc [configuration.md](references/configuration.md), dựng config đúng image version được chọn.
- [ ] Sinh finite config mặc định: `maxEvents: 100`, `throttleMs: 500`; đổi theo yêu cầu rõ của user.
- [ ] Tạo `shadowtraffic-config.json`, `license.env.example` và hướng dẫn network/credentials phù hợp.
- [ ] Parse JSON và lint bằng image đã chọn nếu Docker/license cho phép; báo checks thực sự đã chạy.

Tạo artifact được phép trong yêu cầu. Config generation không tự authorize publish records hoặc
schema registration vào shared/live cluster. Trước khi chạy generator thật cần đích và budget rõ;
không tạo topic thật chỉ vì topic không tồn tại. Isolated test provisioning thuộc scope test đã yêu cầu.

## Correctness

- Key và value có thể khác format, ví dụ string key + Avro value. Serializer độc lập cho mỗi phía.
- TopicNameStrategy không bao phủ mọi subject naming. Xác minh cách lookup/registration của image
  trước khi tuyên bố schema “tự download đúng”. Giữ schema references khi cần.
- Constraint thắng field-name heuristic: integer `customerId` không được tự biến thành UUID string.
  Enum, regex, bounds, nullability, timestamp units, decimal precision phải đúng schema.
- Giữ key/entity ID tương quan và cross-field constraints; random fields độc lập có thể phá nghiệp vụ.
- Mac/Windows Docker không mặc định truy cập host qua `localhost`; xét host.docker.internal hoặc
  shared network với advertised listeners truy cập được. Host network phụ thuộc platform/config.
- Pin image tag/digest để linter và runtime khớp; không hardcode license/secrets thật trong repo.
- Lint pass chỉ xác minh những gì linter hỗ trợ; không chứng minh broker reachable hoặc data contract đúng.

## Đầu ra

Config files, field→generator mapping, source schema/version, rate/count, Docker command, license setup,
network assumptions và trạng thái `JSON parse / vendor lint / smoke generation` riêng.
Không dùng placeholder license để tuyên bố runtime được cấp phép; kiểm tra chính sách lint đúng version.

Ví dụ: “Seed orders 100 Avro events” → string key serializer nếu key là string, Avro value serializer,
finite generator và bounded validation; không tự gửi vào production.

Đánh giá hành vi: [test-cases.md](references/test-cases.md).
