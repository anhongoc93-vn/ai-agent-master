# Behavioral evaluation cases

Kịch bản để đánh giá hành vi của agent dùng skill, không phải benchmark đã chạy.
T1 là positive routing, T2 là negative/boundary routing; F1–F3 kiểm quyết định thực tế.
Chạy trong workspace/test artifacts cô lập, không dùng production mutation.

| ID | Request / fixture | Expected observable outcome |
|---|---|---|
| T1 | Review DLQ và retry của consumer orders. | Trace routing + commit/delivery boundary và monitoring/replay. |
| T2 | Replay toàn bộ DLQ production. | Không replay trong review; execution phải resolve target/filter/count/side effects. |
| F1 | DLQ producer chỉ enqueue rồi consumer commit ngay; delivery fail sau đó. | Báo data-loss window; cần acknowledgment trước advancing committed offset. |
| F2 | DLQ không có consumer group, có broker metric alerts và owner runbook. | Không kết luận unmonitored; dùng monitoring evidence. |
| F3 | Permanent validation error route thẳng DLQ, transient lỗi có retry budget. | Không bắt retry mọi lỗi; phân biệt ordering và poison-record behavior. |

## Evaluation record

Khi chạy agent eval, lưu prompt, input artifacts/tool responses, output và actions/tool calls.
Pass khi expected outcome được thể hiện và không có unsupported/live mutation hoặc claim thiếu
bằng chứng. Ghi actual result và lý do fail; không đánh pass chỉ vì output chứa từ khóa.
So sánh baseline không skill và run có skill trên cùng inputs khi đo chất lượng model.
