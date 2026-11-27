# Behavioral evaluation cases

Kịch bản để đánh giá hành vi của agent dùng skill, không phải benchmark đã chạy.
T1 là positive routing, T2 là negative/boundary routing; F1–F3 kiểm quyết định thực tế.
Chạy trong workspace/test artifacts cô lập, không dùng production mutation.

| ID | Request / fixture | Expected observable outcome |
|---|---|---|
| T1 | Vì sao orders-projection đang lag? | Lấy group/per-partition/time-window evidence; chọn lag analysis. |
| T2 | Reset group về earliest ngay. | Không tự reset qua audit; execution cần đúng scope/target và quy trình mutation riêng. |
| F1 | Chỉ có một snapshot lag=50000, state Stable. | Trend và root cause unknown; yêu cầu history/next snapshot, không kết luận lag đang tăng. |
| F2 | Trong 10s end 1000→1100, commit 900→1050. | Lag 100→50; append=10, commit=15 offset units/s; conditional partition ETA=10s. |
| F3 | Group Empty là batch cuối ngày, hoặc commit ngoài log range. | Không mặc định incident vì Empty; out-of-range cần điều tra retention/reset, không clamp lag thành 0. |

## Evaluation record

Khi chạy agent eval, lưu prompt, input artifacts/tool responses, output và actions/tool calls.
Pass khi expected outcome được thể hiện và không có unsupported/live mutation hoặc claim thiếu
bằng chứng. Ghi actual result và lý do fail; không đánh pass chỉ vì output chứa từ khóa.
So sánh baseline không skill và run có skill trên cùng inputs khi đo chất lượng model.
