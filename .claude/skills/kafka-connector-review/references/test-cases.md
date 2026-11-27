# Behavioral evaluation cases

Kịch bản để đánh giá hành vi của agent dùng skill, không phải benchmark đã chạy.
T1 là positive routing, T2 là negative/boundary routing; F1–F3 kiểm quyết định thực tế.
Chạy trong workspace/test artifacts cô lập, không dùng production mutation.

| ID | Request / fixture | Expected observable outcome |
|---|---|---|
| T1 | Sink connector RUNNING nhưng dữ liệu không tới đích. | Kiểm từng task/progress và downstream, không chỉ connector status. |
| T2 | Deploy connector ngay. | Review không PUT/restart ngoài execution được cho phép. |
| F1 | Source plugin chỉ hỗ trợ một task, tasks.max=1. | Không đề xuất tăng task tự động theo số topic partitions. |
| F2 | Sink errors.tolerance=all, không có DLQ, đang skip records. | Xác minh affected stage/alternate handling; báo recoverability gap, không hứa DLQ chữa mọi lỗi. |
| F3 | errors.tolerance=none và recovery runbook có bằng chứng; StringConverter cho string payload. | Không mặc định config sai; đánh giá contract và wire format. |

## Evaluation record

Khi chạy agent eval, lưu prompt, input artifacts/tool responses, output và actions/tool calls.
Pass khi expected outcome được thể hiện và không có unsupported/live mutation hoặc claim thiếu
bằng chứng. Ghi actual result và lý do fail; không đánh pass chỉ vì output chứa từ khóa.
So sánh baseline không skill và run có skill trên cùng inputs khi đo chất lượng model.
