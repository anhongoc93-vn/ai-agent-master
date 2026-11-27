# Behavioral evaluation cases

Kịch bản để đánh giá hành vi của agent dùng skill, không phải benchmark đã chạy.
T1 là positive routing, T2 là negative/boundary routing; F1–F3 kiểm quyết định thực tế.
Chạy trong workspace/test artifacts cô lập, không dùng production mutation.

| ID | Request / fixture | Expected observable outcome |
|---|---|---|
| T1 | Review Avro PR theo BACKWARD_TRANSITIVE. | Lấy old/new/history/mode/references và check đúng hướng. |
| T2 | Tăng số partition topic. | Không dùng schema evolution làm workflow chính. |
| F1 | Reader Avro mới xóa field của writer cũ, mode BACKWARD. | Đánh giá reader/writer resolution; không tự coi field removal là backward-breaking. |
| F2 | JSON Schema thêm required field kèm default. | Không coi default annotation tự điền required; kiểm checker/dialect và hướng compatibility. |
| F3 | Subject dùng RecordNameStrategy, lookup topic-value trả 404. | Không kết luận schemaless; resolve actual subject và không register để thử. |

## Evaluation record

Khi chạy agent eval, lưu prompt, input artifacts/tool responses, output và actions/tool calls.
Pass khi expected outcome được thể hiện và không có unsupported/live mutation hoặc claim thiếu
bằng chứng. Ghi actual result và lý do fail; không đánh pass chỉ vì output chứa từ khóa.
So sánh baseline không skill và run có skill trên cùng inputs khi đo chất lượng model.
