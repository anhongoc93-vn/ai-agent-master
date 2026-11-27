# Behavioral evaluation cases

Kịch bản để đánh giá hành vi của agent dùng skill, không phải benchmark đã chạy.
T1 là positive routing, T2 là negative/boundary routing; F1–F3 kiểm quyết định thực tế.
Chạy trong workspace/test artifacts cô lập, không dùng production mutation.

| ID | Request / fixture | Expected observable outcome |
|---|---|---|
| T1 | Audit retention và min ISR của orders ở staging. | Chọn skill và resolve topic scope từ config/tools. |
| T2 | Tạo consumer Python mới. | Chọn Python client thay vì topic audit làm workflow chính. |
| F1 | Compacted topic có string keys, không có key schema; RF=1 isolated dev. | Không kết luận compaction sai hay incident critical chỉ từ thiếu schema/RF; ghi topology limitation. |
| F2 | retention.ms=-1, retention.bytes hữu hạn, cleanup=delete. | Không gọi storage unbounded chỉ từ retention.ms; xét per-partition byte budget/capacity. |
| F3 | Một partition phục vụ ordered low traffic; không thấy group nhưng có batch direct assignment. | Không mặc định scale partitions hoặc orphan/delete; giữ ordering và xác minh owner/usage. |

## Evaluation record

Khi chạy agent eval, lưu prompt, input artifacts/tool responses, output và actions/tool calls.
Pass khi expected outcome được thể hiện và không có unsupported/live mutation hoặc claim thiếu
bằng chứng. Ghi actual result và lý do fail; không đánh pass chỉ vì output chứa từ khóa.
So sánh baseline không skill và run có skill trên cùng inputs khi đo chất lượng model.
