---
name: kafka-topic-audit
description: Audit cấu hình Kafka topic về durability, replication, min ISR, retention, partitions, compaction và ownership. Dùng khi cần topic health check, kiểm tra mất dữ liệu hoặc production readiness của topic. Chỉ review và đề xuất, không tự tạo/xóa hay thay cấu hình topic.
license: MIT
metadata:
  source: https://github.com/lensesio/agentic-engineering-for-apache-kafka/tree/8cee08b1681c38c1daef956ce8b3d9c515fde765/skills/kafka-topic-audit
---

# Kafka Topic Audit

## Workflow

- [ ] Xác định environment/tier, topic scope, broker count và durability/replay SLO từ context.
- [ ] Thu thập config hiệu lực, nguồn override/default, partitions, replicas, ISR và leader health.
- [ ] Đọc [audit-rules.md](references/audit-rules.md), áp theo workload và deployment thực tế.
- [ ] Đối chiếu producer acks, consumer lag/recovery window, capacity và metadata/owner.
- [ ] Báo findings có bằng chứng, thay đổi đề xuất và verification; ghi coverage chưa có.

Khám phá tool MCP thực tế cho topic describe/config/partition health; có thể dùng CLI/API đã cấu hình.
Theo pagination; tận dụng batch và chỉ describe sâu topic có dấu hiệu vấn đề. Không bắt buộc
cluster khỏe mới được audit: chính lỗi leader/ISR là bằng chứng cần giữ lại. Không có live access
thì review manifests/IaC và ghi `static`; không bịa RF/ISR hiện tại.

## Các phân biệt bắt buộc

- Kiểm tra RF + `min.insync.replicas` + producer `acks` cùng nhau; RF một mình không chứng minh durability.
- `retention.ms=-1` còn phải xét `retention.bytes`, cleanup policy và capacity trước khi gọi “unbounded”.
- Compaction cần record key hợp lệ, không bắt buộc key phải đăng ký Schema Registry.
- Một partition có thể đúng cho global ordering/low traffic. Không dùng 100 partitions làm ngưỡng lỗi chung.
- Không có consumer group chỉ là ứng viên orphan; kiểm tra direct assignment, batch jobs, producer,
  replication và owner trước khi khuyến nghị retirement. Không tự xóa.
- Naming/description/schema là governance theo convention của team; internal/changelog topics có quy tắc riêng.

## Đầu ra

`Topic | Evidence + source/time | Impact | Severity/confidence | Recommendation | Verify`

Nêu số topic đã kiểm tra trên tổng số nhìn thấy, resource không có quyền đọc, giá trị hiệu lực
so với desired config và giả định SLO. Severity phụ thuộc khả năng mất dữ liệu/gián đoạn thực tế;
single-broker dev là limitation, không mặc định incident critical.

Ví dụ: “Audit retention orders ở staging” → chỉ lấy topic liên quan, đối chiếu replay window và
lag; nếu chỉ có YAML thì báo risk từ YAML, chưa xác minh deployment.

Audit là read-only. Thay đổi partition count hoặc retention có tác động tới ordering/replay;
chỉ thực thi khi được cho phép cho đúng resource.

Đánh giá hành vi: [test-cases.md](references/test-cases.md).
