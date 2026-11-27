---
name: kafka-shadowtraffic-java
description: Tạo Java/JUnit integration test dùng Testcontainers và ShadowTraffic cho Kafka pipeline, có network listeners, schema setup, bounded generation và business assertions. Dùng khi cần test Kafka consumer Java bằng synthetic data. Với config Docker độc lập dùng kafka-shadowtraffic.
license: MIT
metadata:
  source: https://github.com/lensesio/agentic-engineering-for-apache-kafka/tree/8cee08b1681c38c1daef956ce8b3d9c515fde765/skills/kafka-shadowtraffic-java
---

# Kafka ShadowTraffic Java

## Workflow

- [ ] Đọc Java/JUnit/Testcontainers versions, Maven/Gradle wrapper, package/test layout và CI profile.
- [ ] Lấy input schema/fixtures hoặc config có sẵn; chỉ dùng Kafka discovery khi test thật sự cần live contract.
- [ ] Đọc [test-design.md](references/test-design.md), dựng isolated Kafka/network và Registry nếu format cần.
- [ ] Adapt config thành test resource riêng: finite event count, internal bootstrap/registry endpoints.
- [ ] Provision topic/registered schemas trong isolated test, wire application under test rồi start generator.
- [ ] Chạy compile/test phù hợp, kiểm tra timeout/cleanup và báo phần bị chặn bởi Docker/license.

Nếu cài cùng bộ, có thể dùng [kafka-shadowtraffic](../kafka-shadowtraffic/SKILL.md) để dựng generator.
Nếu skill kia không có, dùng reference đi kèm; không yêu cầu cài skill phụ để làm test.
Không tự đổi Maven sang Gradle, JUnit version hay cả dependency stack.

## Các lỗi phải tránh

- Chọn KafkaContainer class, artifact và image tương thích với Testcontainers major version.
  Không trộn constructor/import của bản cũ với package/artifact bản mới.
- JVM test dùng `getBootstrapServers()`; container peers dùng listener được đăng ký rõ.
  Network alias một mình không tạo advertised listener đúng. Không mặc định `kafka:9092` luôn chạy.
- Startup order ≠ readiness. Đợi Kafka metadata và Registry endpoint trước schema registration/generation.
- Schema Registry mới rỗng: đăng ký fixture schema/references trước generator nếu dùng lookup.
  Chỉ đổi URL từ production sang test không mang schema theo.
- Finite `maxEvents` không thay deadline cho poll/assert/startup; đặt test-wide timeout và bounded waits.
- Process hữu hạn có thể exit thành công rất nhanh; wait strategy phải phù hợp one-shot job.
- Assert hành vi của consumer thật: side effects, invalid records, ordering nếu contract cần.
  Chỉ đếm records từ generator là infrastructure smoke test, chưa chứng minh ứng dụng đúng.
- Dùng unique test topic/group/run ID, cleanup consumers/containers/network ngay cả khi assertion fail.

## Đầu ra

Test class, config/schema resources, dependency changes có scope test, lệnh wrapper để chạy,
license env var names và kết quả compile/integration riêng. Secrets từ CI/environment, không hardcode.
Thiếu Docker/license thì báo `not run` cho integration; không bỏ assertion để làm suite xanh.

Ví dụ: “Test consumer orders bằng ShadowTraffic” → start consumer thật và assert DB projection;
nếu chỉ seed rồi poll topic thì gắn nhãn smoke test và nêu coverage thiếu.

Đánh giá hành vi: [test-cases.md](references/test-cases.md).
