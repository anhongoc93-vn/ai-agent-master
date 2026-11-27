---
name: kafka-schema-review
description: Review Kafka schema evolution cho Avro, Protobuf và JSON Schema, bao gồm compatibility mode, schema references, subject naming và rollout. Dùng khi đổi event contract, review PR schema hoặc xác minh breaking change. Không tự register/delete schema hay đổi compatibility mode.
license: MIT
metadata:
  source: https://github.com/lensesio/agentic-engineering-for-apache-kafka/tree/8cee08b1681c38c1daef956ce8b3d9c515fde765/skills/kafka-schema-review
---

# Kafka Schema Review

## Workflow

- [ ] Lấy old/new schema, format, key/value, subject strategy, versions/references và consumer inventory.
- [ ] Đọc effective subject compatibility và global fallback; xác định transitive hay latest-only.
- [ ] Đọc [compatibility.md](references/compatibility.md), so writer/reader theo đúng hướng.
- [ ] Dùng compatibility-check endpoint hoặc library/compiler đúng format; không register để thử.
- [ ] Kết hợp wire compatibility, application semantics, replay horizon và rollout plan.

Không mặc định subject luôn là `topic-value`: có RecordNameStrategy, TopicRecordNameStrategy và
custom strategies. Lookup thất bại/403 không đồng nghĩa schema không tồn tại. Giữ references của
schema và phân biệt proposed file với registered version. Thiếu registry thì static review vẫn
hữu ích nhưng kết luận compatibility phải ghi phạm vi kiểm tra.

## Cách quyết định

- BACKWARD: reader mới đọc data writer cũ. FORWARD: reader cũ đọc data writer mới.
- FULL cần cả hai hướng; TRANSITIVE cần lịch sử thuộc policy, không chỉ latest.
- Không áp một bảng “optional/default” chung cho cả ba format.
- Registry pass không bảo đảm nghiệp vụ: đổi đơn vị tiền, timezone, ID meaning, enum handling
  hoặc partition key có thể phá consumer dù wire format vẫn hợp lệ.
- Rename/remove key fields có thể thay partitioning và compaction identity; kiểm tra migration.

## Đầu ra

`Schema path | Old → New | Format/direction/mode | Evidence | Risk | Safe migration | Verification`

Nêu subject/version/base revision, compiler/API check đã chạy và response đã redacted.
Phân biệt `compatible`, `incompatible`, `unknown` cho từng hướng; chỉ đưa verdict tổng hợp
trong scope đã kiểm tra. Không hạ compatibility về NONE để làm check xanh.

Ví dụ: “Xóa field Avro có breaking không?” → xét reader/writer + defaults của reader theo mode;
không kết luận mọi xóa required field đều phá backward compatibility.

Đánh giá hành vi: [test-cases.md](references/test-cases.md).
