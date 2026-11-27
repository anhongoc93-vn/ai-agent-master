# Dùng bộ Kafka skills

11 skills đặt trong `.claude/skills/kafka-*/`, theo convention của AI-Agent-Master.
Không cần đưa vào always-on imports: description giúp chọn đúng skill theo yêu cầu.

## Bắt đầu

Với Claude Code, mở project để khám phá các project skills rồi gọi `/kafka-engineering` hoặc skill
chuyên biệt. Với agent hỗ trợ thư mục skills khác, copy nguyên các thư mục `kafka-*` sang vị trí
skill discovery được agent đó cấu hình; mỗi skill giữ references, scripts và license của mình.
Invocation syntax phụ thuộc agent; metadata `agents/openai.yaml` đi kèm cho môi trường hỗ trợ.
Bộ được tạo trong project này; không phải đã cài toàn cục vào máy hay tự cấu hình Kafka MCP.

## Ví dụ prompts

| Mục tiêu | Prompt |
|---|---|
| Tổng review | `/kafka-engineering Kiểm tra pipeline orders trước production từ repo này; chỉ review.` |
| Topic | `/kafka-topic-audit Audit retention, RF và min ISR của orders.created ở staging.` |
| Lag | `/kafka-consumer-lag Phân tích orders-projection từ hai snapshot offset, chưa reset offsets.` |
| Performance | `/kafka-perf-review Review confluent-kafka client trong services/payments theo p99 200ms.` |
| Schema | `/kafka-schema-review So sánh schema trong diff với base, xét BACKWARD_TRANSITIVE và replay.` |
| Security | `/kafka-security-audit Review TLS/SASL/ACL của manifests production, che mọi secrets.` |
| Connector | `/kafka-connector-review Phân tích task FAILED của sink orders từ config và log này.` |
| DLQ | `/kafka-dlq-review Kiểm tra delivery-ack trước commit và replay dedupe của orders worker.` |
| Python | `/kafka-python-client Thêm producer vào FastAPI hiện có cho orders.created, giữ package manager.` |
| Test data | `/kafka-shadowtraffic Tạo config 100 events cho orders ở local; chỉ tạo và lint config.` |
| Java test | `/kafka-shadowtraffic-java Tạo isolated integration test cho Java consumer với schema fixture.` |

## Khi không có Kafka MCP

Vẫn review code/config/schema và log/snapshot được cung cấp. Mọi report ghi rõ static/supplied/live.
Để audit cluster thật, dùng Kafka MCP hoặc CLI/API đã được cấu hình với quyền đọc phù hợp.
Không có tool không đồng nghĩa cluster lỗi; không có quyền đọc không đồng nghĩa resource vắng mặt.

## Kiểm tra bộ skills

`python3 scripts/validate_suite.py` từ thư mục `kafka-engineering` dùng Python stdlib kiểm structure,
local links, limits, license, UI metadata presence và test-case coverage cho đủ 11 skills.
Validator chuẩn `skill-creator/scripts/quick_validate.py` cần PyYAML và chạy riêng cho từng skill.
`python3 ../kafka-consumer-lag/scripts/test_analyze_lag.py` kiểm logic phân tích snapshot offline.

`references/test-cases.md` mỗi skill là kịch bản behavioral eval có expected outcomes. Đây không
phải kết quả benchmark model và không chứng minh kết nối Kafka/ShadowTraffic thực tế đã chạy.
