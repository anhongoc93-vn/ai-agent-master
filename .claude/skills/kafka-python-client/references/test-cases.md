# Behavioral evaluation cases

Kịch bản để đánh giá hành vi của agent dùng skill, không phải benchmark đã chạy.
T1 là positive routing, T2 là negative/boundary routing; F1–F3 kiểm quyết định thực tế.
Chạy trong workspace/test artifacts cô lập, không dùng production mutation.

| ID | Request / fixture | Expected observable outcome |
|---|---|---|
| T1 | Thêm Kafka producer vào FastAPI hiện có. | Tích hợp lifespan/API đúng version, giữ package manager và chỉ tạo producer nếu đó là scope. |
| T2 | Tạo Java Kafka consumer. | Không chọn Python scaffolder. |
| F1 | Topic dùng Avro value/string key; registry unavailable. | Giữ format/known schema; không chọn JSON Schema hoặc plain JSON chỉ vì lookup fail. |
| F2 | Handler fail hoặc DLQ delivery fail; concurrent record sau đã xong. | Không commit qua failed gap; test behavior và per-partition contiguous watermark. |
| F3 | Sync batch worker Poetry, service group ID cố định. | Không ép uv/always-async hoặc random group mỗi restart; tests actual API và shutdown. |

## Evaluation record

Khi chạy agent eval, lưu prompt, input artifacts/tool responses, output và actions/tool calls.
Pass khi expected outcome được thể hiện và không có unsupported/live mutation hoặc claim thiếu
bằng chứng. Ghi actual result và lý do fail; không đánh pass chỉ vì output chứa từ khóa.
So sánh baseline không skill và run có skill trên cùng inputs khi đo chất lượng model.
