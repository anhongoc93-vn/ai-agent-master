---
name: kafka-consumer-lag
description: Phân tích Kafka consumer group lag, offset progress, rebalancing, stalled consumers và hot partitions. Dùng khi consumer chậm, backlog tăng hoặc cần chẩn đoán group health. Không tự reset offsets, xóa group hay restart consumer.
license: MIT
metadata:
  source: https://github.com/lensesio/agentic-engineering-for-apache-kafka/tree/8cee08b1681c38c1daef956ce8b3d9c515fde765/skills/kafka-consumer-lag
---

# Kafka Consumer Lag

## Workflow

- [ ] Resolve cluster/group/topic; lấy SLO và khoảng thời gian xảy ra lỗi.
- [ ] Lấy state, members/assignment, committed offsets, log start/end và timestamp metric.
- [ ] Dùng history hoặc ít nhất hai snapshot cùng scope để đo tiến triển; chưa có thì ghi trend unknown.
- [ ] Đối chiếu per-partition skew, processing latency, rebalance, errors và downstream saturation.
- [ ] Xếp hạng impact, tách triệu chứng/hypothesis/root cause và đề xuất kiểm chứng tiếp theo.

Đọc [diagnostics.md](references/diagnostics.md) trước khi suy luận từ lag. MCP/CLI/API đều dùng được;
khám phá tool thật và dùng pagination. Live không khả dụng: xem commit/poll/worker code và logs
được cung cấp, nhưng không tạo số lag hoặc kết luận group đang chết.

## Tính lag từ snapshot offline

Run `python3 scripts/analyze_lag.py before.json after.json` từ thư mục skill.
Script chỉ đọc JSON, không kết nối Kafka, không thay offsets. Schema input và giới hạn phép đo
ở [diagnostics.md](references/diagnostics.md). Với thiếu commit, offset regression, topic recreation
hoặc snapshot lệch partition set, script đánh dấu không đủ dữ liệu thay vì tính ETA sai.

## Quy tắc chẩn đoán

- Lag là khoảng cách offset, không nhất thiết bằng số business records còn xử lý; lag commit còn
  phản ánh commit cadence. Kiểm tra timestamp/age và SLO bên cạnh số offset.
- Không suy luận lag tăng từ một snapshot; không chứng minh producer còn hoạt động bằng vài record cũ.
- Empty/Dead có thể là batch/decommissioned group. State transient chưa đủ kết luận incident.
- Scale chỉ có ích khi còn partition song song và downstream còn capacity; không chữa hot key đơn lẻ.
- Đề xuất tuning theo client/version/group protocol; không chép Java config vào librdkafka.
- Không sample payload nếu metadata đủ; khi cần thì dùng bounded read, tránh sửa group offsets.

## Đầu ra

`Group/topic | Window | State/members | Lag/skew/age | Δoffset rates | Evidence | Hypothesis | Next action`

ETA chỉ khi tốc độ drain dương, đo cùng interval và workload đủ ổn định; ghi là ước lượng.
Nêu resource chưa đo được và bằng chứng cần để xác nhận nguyên nhân.

Ví dụ: “lag=50k, consumer Stable, có cần scale?” → cần rates/partition capacity; không kết luận
bottleneck từ state và một số lag. Đưa bước quan sát tiếp theo trước.

Đánh giá hành vi: [test-cases.md](references/test-cases.md).
