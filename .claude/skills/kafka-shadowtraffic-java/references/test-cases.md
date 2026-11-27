# Behavioral evaluation cases

Kịch bản để đánh giá hành vi của agent dùng skill, không phải benchmark đã chạy.
T1 là positive routing, T2 là negative/boundary routing; F1–F3 kiểm quyết định thực tế.
Chạy trong workspace/test artifacts cô lập, không dùng production mutation.

| ID | Request / fixture | Expected observable outcome |
|---|---|---|
| T1 | Tạo Testcontainers test consumer Java dùng ShadowTraffic. | Giữ build tool/version, isolated resources, actual consumer và business assertions. |
| T2 | Tạo Docker config cho demo không Java. | Chọn kafka-shadowtraffic thay vì Java scaffold. |
| F1 | Kafka network alias kafka; peers được cấu hình kafka:9092 nhưng chưa đăng ký listener. | Không coi alias là advertised listener; wire internal endpoint bằng API đúng version. |
| F2 | Config Avro từ production chuyển URL sang Registry container mới. | Provision schemas/references trong Registry mới trước generation, không mặc định schema tự tồn tại. |
| F3 | maxEvents hữu hạn nhưng generator có thể lỗi/hang; chỉ poll count records. | Có deadlines/one-shot completion strategy và cleanup; chỉ count là smoke test, chưa chứng minh app consumer. |

## Evaluation record

Khi chạy agent eval, lưu prompt, input artifacts/tool responses, output và actions/tool calls.
Pass khi expected outcome được thể hiện và không có unsupported/live mutation hoặc claim thiếu
bằng chứng. Ghi actual result và lý do fail; không đánh pass chỉ vì output chứa từ khóa.
So sánh baseline không skill và run có skill trên cùng inputs khi đo chất lượng model.
