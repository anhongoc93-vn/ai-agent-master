# Lag diagnostics

## Offset arithmetic

Cho cùng partition, cùng group, hai timestamp cách nhau `dt > 0`:

```text
lag(t)          = end_offset(t) - committed_offset(t)
append_rate     = (end_after - end_before) / dt
commit_rate     = (commit_after - commit_before) / dt
lag_growth_rate = (lag_after - lag_before) / dt
net_drain_rate  = commit_rate - append_rate
ETA_seconds     = lag_after / net_drain_rate    chỉ khi net_drain_rate > 0
```

Đơn vị là offset units/sec. Compaction, transaction/control records và isolation level có thể
làm offset gaps khác số records thực. Commit cadence có thể làm lag răng cưa dù processing đều.
Với `read_committed`, phân biệt log end, high watermark và last stable offset của tool đang dùng.

Nếu committed offset dưới log start: record cần đọc có thể đã hết retention. Nếu commit vượt
end hoặc end giảm: cần kiểm tra reset, truncation, topic recreation, metric inconsistency.
Không ép negative lag thành 0. Commit thiếu: progress unknown, không mặc định bằng 0.

## Hypothesis → evidence

| Symptom | Evidence xác nhận | Action ứng viên |
|---|---|---|
| Lag tăng đều trên mọi partition | append > commit nhiều windows, processing/downstream saturated | Profile processing; scale khi còn partitions/capacity |
| Một partition lag lớn | per-key/per-partition ingress, assignment, record processing errors | Xử lý hot key hoặc slow record; thêm consumer không chia được một partition |
| Lag spike quanh rebalance | rebalance events/time, poll interval violations, rollout logs | Sửa poll/processing lifecycle; chọn assignor theo client + group protocol |
| Không tiến triển dù members Stable | commit history, thread liveness, retries, downstream timeout | Phân biệt process sống với xử lý thành công |
| Empty/Dead | expected schedule, deployment/owner, nonzero backlog, ingress age | Chỉ incident khi trái expected lifecycle/SLO |

Tuổi oldest pending record cần phép đo riêng; total lag không suy ra thời gian chờ đáng tin
khi thiếu traffic/processing history. Nếu chỉ có một snapshot, báo current state và next observation.

## Input cho `scripts/analyze_lag.py`

Mỗi file JSON cần identity và epoch timestamp (seconds); không dùng tên display thay cluster ID
nếu có nhiều clusters cùng tên. Ví dụ một snapshot:

```json
{
  "cluster": "staging-cluster-id",
  "group": "orders-projection",
  "timestamp": 1000,
  "partitions": [
    {"topic": "orders.created", "partition": 0, "start": 0, "end": 1000, "committed": 900,
     "topic_id": "optional-kafka-topic-uuid"}
  ]
}
```

`start` và `topic_id` optional; `committed` có thể null. `end` và `partition` là nonnegative integers.
`timestamp` là finite number. `start`, nếu có, không được lớn hơn `end`.
Hai file phải có cùng cluster/group và timestamp tăng. Duplicate partition rows là input error.
Không có topic_id thì không thể phát hiện mọi trường hợp topic recreation; output ghi limitation.

Output per-partition có `status`, offsets, rates/ETA khi đủ điều kiện. Set partition thay đổi
được đánh dấu; không đưa aggregate trend/ETA khi coverage thiếu hoặc offset discontinuity.
ETA của từng partition chỉ là stationary estimate, không phải lời hứa hoàn tất backlog.

Run `python3 scripts/test_analyze_lag.py` để kiểm tra offline arithmetic/error handling.
MCP export phải được map rõ sang schema này; không giả định field `lag` từ vendor có cùng semantics.
