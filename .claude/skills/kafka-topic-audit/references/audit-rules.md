# Topic audit decision rules

Áp cho effective configuration; lưu topic override, inherited broker default và nguồn quan sát.

| Control | Evidence cần có | Cách đánh giá |
|---|---|---|
| Availability | leader, replicas, ISR, offline/under-replicated partitions | Offline partition có impact trực tiếp; ISR giảm cần đối chiếu maintenance và timeline |
| Durability | RF, min ISR, producer acks, failure domains | RF=3/min ISR=2/acks=all là baseline phổ biến cho workload durable, không phải mọi topology |
| Write availability | min ISR so với ISR hiện tại | ISR dưới min ISR chặn durable writes; min ISR lớn hơn RF là cấu hình không khả thi |
| Data retention | cleanup policies, retention.ms/bytes, segment policy | Đối chiếu consumer outage + recovery + replay window; byte/time limits có thể cắt data sớm hơn dự kiến |
| Capacity | ingress bytes/sec, growth, replicas, disk/headroom | Ước lượng lưu trữ với measured traffic và compression; ghi sai số, không coi logical bytes là disk thực |
| Compaction | record keys, tombstones, cleaner health, restore behavior | Không yêu cầu key schema; compact không bảo đảm lịch sử đầy đủ hay xóa tức thì |
| Partitions | processing throughput, key skew, ordering, future growth | Thêm partitions có thể đổi key→partition mapping, cần migration/ordering review |
| Ownership | owner, purpose, data class, schema/format | Naming chỉ là team policy; kiểm tra internal topic exemptions |

`retention.bytes` là giới hạn theo partition; không mặc định là tổng budget của topic.
Policy `compact,delete` vẫn có thể xóa dữ liệu theo retention. Compacted topics cần đủ
`delete.retention.ms` cho consumers/restore đọc tombstones theo contract.

## Severity theo impact

- Critical: đã quan sát outage hoặc nguy cơ data loss trái contract có bằng chứng cụ thể.
- Warning: cấu hình làm recovery/durability không đạt SLO đã biết nhưng chưa thấy impact.
- Suggestion: governance/efficiency improvement chưa vi phạm contract.
- Unknown: thiếu live/config/SLO evidence; ghi yêu cầu kiểm chứng, không nâng severity thay cho evidence.

RF=1 trong isolated demo là giới hạn chấp nhận được nếu đúng mục đích. RF=1 trên production
durable pipeline là risk cần nêu rõ; không tự nâng RF khi broker count không đủ.
Không đổi retention chỉ để hết disk: cần tính cửa sổ consumer recovery và tính không thể phục hồi
của record đã bị delete. Không khuyến nghị rename topic như một config toggle.

## Orphan investigation

Danh sách consumer groups không đầy đủ usage inventory. Kiểm tra producer ingress, scheduled
jobs/direct assignment, mirror/replication, legal retention, owner và observability access.
Kết quả nên là “candidate for owner review”; retirement cần evidence và authorization riêng.

## Nguồn đối chiếu

[Apache Kafka topic configuration](https://kafka.apache.org/41/configuration/topic-configs/).
Đọc lại tài liệu đúng broker/distribution version trước khi đưa giá trị config cụ thể.
