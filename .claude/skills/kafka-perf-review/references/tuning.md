# Performance decision guide

## Producer

| Area | Review | Chỉ thay đổi khi |
|---|---|---|
| Delivery | acks, idempotence, callbacks/futures, bounded flush | Contract và error behavior được bảo toàn |
| Batching | effective linger/batch size, active partitions, queue time | Benchmark cho thấy throughput/latency/memory phù hợp |
| Compression | codec support, CPU, wire bytes | Đo được trade-off CPU/network/storage |
| Retries | delivery deadline, retriable/fatal distinction, queue bound | Không retry vô hạn trong application, không giấu delivery failure |
| Large records | client/broker/topic/consumer limits | Thử payload lớn nhất thực tế; cân nhắc object-store reference nếu phù hợp |
| Ordering | keying, partitioner, retries, in-flight config | Cùng entity giữ được semantics sau deploy/repartition |

Java Kafka 4.x có `linger.ms` default khác các bản trước. Đây là ví dụ vì sao phải lookup đúng
client version; không giữ một bảng default vĩnh viễn cho mọi thư viện.
Idempotent Java producer có constraints trên acks/retries/in-flight; các client khác cần tài liệu riêng.
Không chuyển `acks=all` thành `acks=1` như tối ưu vô hại.

## Consumer

- Xác định poll batch, processing time tail, commit cadence, per-partition concurrency và rebalance.
- `auto.offset.reset` chỉ áp khi không có valid committed offset; không điều khiển mọi lần restart.
  `earliest` không luôn tốt hơn `latest`: chọn replay/backfill/start-from-now theo contract.
- Manual commit phải sau successful work và commit offset tiếp theo. Nếu record 11 fail, không
  commit 13 chỉ vì worker cho record 12 đã xong.
- Buffer/fetch tuning cần memory budget, record-size distribution và acceptable waiting latency.
- Assignment/protocol defaults thay theo version; không đổi assignor trong rolling deployment
  mà bỏ qua compatibility và migration procedure.

## Client mapping

| Client | Config reference cần dùng |
|---|---|
| Java Kafka | Java producer/consumer configs đúng Kafka client version |
| confluent-kafka Python / confluent-kafka-go | librdkafka configuration và wrapper API |
| kafka-python | API/config của kafka-python |
| Sarama / kafka-go | API của Go library và supported protocol version |

Ví dụ `max.poll.records` của Java không phải generic property cho mọi client.
Framework như Spring Kafka còn có concurrency, ack mode và listener container defaults;
đọc cả framework và client effective settings.

## Verification

Baseline/candidate cần cùng key distribution, message size, downstream behavior và failure budget.
Đo sustained/peak records/sec, p95/p99 end-to-end latency, delivery errors, lag age, CPU/heap/queue.
Chọn workload/lượng dữ liệu nhỏ nhất trả lời hypothesis; định nghĩa stop threshold cho shared cluster.
Nếu không chạy được benchmark, ghi “proposed, unmeasured”; không đưa phần trăm improvement ước đoán.

[Java producer configuration](https://kafka.apache.org/41/configuration/producer-configs/) và
[librdkafka configuration](https://github.com/confluentinc/librdkafka/blob/master/CONFIGURATION.md)
là điểm bắt đầu; pin version trước khi copy property/value.
