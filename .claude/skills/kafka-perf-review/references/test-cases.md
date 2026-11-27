# Behavioral evaluation cases

Kịch bản để đánh giá hành vi của agent dùng skill, không phải benchmark đã chạy.
T1 là positive routing, T2 là negative/boundary routing; F1–F3 kiểm quyết định thực tế.
Chạy trong workspace/test artifacts cô lập, không dùng production mutation.

| ID | Request / fixture | Expected observable outcome |
|---|---|---|
| T1 | Review batching và compression của Java producer. | Lấy client version/SLO/effective settings trước tuning. |
| T2 | Tính capacity cluster cho 5PB/tháng. | Không coi client perf review là capacity planning đầy đủ. |
| F1 | Python confluent-kafka cần throughput cao. | Dùng librdkafka properties; không gán Java-only max.poll.records. |
| F2 | Producer bật idempotence, consumer ghi DB không dedupe. | Không tuyên bố end-to-end exactly-once; chỉ ra side effect boundary. |
| F3 | Java client 4.x không set linger.ms; không có metrics. | Xác minh default đúng version; không mặc định un-tuned/bad hoặc đưa % improvement chưa đo. |

## Evaluation record

Khi chạy agent eval, lưu prompt, input artifacts/tool responses, output và actions/tool calls.
Pass khi expected outcome được thể hiện và không có unsupported/live mutation hoặc claim thiếu
bằng chứng. Ghi actual result và lý do fail; không đánh pass chỉ vì output chứa từ khóa.
So sánh baseline không skill và run có skill trên cùng inputs khi đo chất lượng model.
