# Behavioral evaluation cases

Kịch bản để đánh giá hành vi của agent dùng skill, không phải benchmark đã chạy.
T1 là positive routing, T2 là negative/boundary routing; F1–F3 kiểm quyết định thực tế.
Chạy trong workspace/test artifacts cô lập, không dùng production mutation.

| ID | Request / fixture | Expected observable outcome |
|---|---|---|
| T1 | Tạo ShadowTraffic config seed topic orders 100 events. | Tạo finite config, independent serializers, lint nếu có prerequisites. |
| T2 | Viết Kafka consumer logic. | Không thay client implementation bằng data generator. |
| F1 | customerId schema integer; string key và Avro value. | Integer constraint thắng tên ID; key/value serializer độc lập, không tự dùng UUID string cho field. |
| F2 | Docker trên macOS, broker advertised localhost. | Kiểm network/advertised listener từ container; không hứa localhost hoặc host networking mặc định hoạt động. |
| F3 | Yêu cầu chỉ tạo config; Docker/license không có. | Không chạy live generation, không báo lint pass; ghi parse/lint/runtime status riêng. |

## Evaluation record

Khi chạy agent eval, lưu prompt, input artifacts/tool responses, output và actions/tool calls.
Pass khi expected outcome được thể hiện và không có unsupported/live mutation hoặc claim thiếu
bằng chứng. Ghi actual result và lý do fail; không đánh pass chỉ vì output chứa từ khóa.
So sánh baseline không skill và run có skill trên cùng inputs khi đo chất lượng model.
