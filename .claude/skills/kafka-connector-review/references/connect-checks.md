# Kafka Connect review checks

## Runtime evidence

Lấy connector + từng task status, trace đã redacted, worker/plugin versions và progress metrics.
Status RUNNING với zero source activity có thể đúng; dùng expected input và source offsets để xét.
Config export có thể che secret placeholders; đừng ghi missing credential chỉ vì masked value.

## Error paths

| Area | Review |
|---|---|
| Framework errors | Converter/SMT failure handling, effective tolerance, retry budget |
| Sink record errors | DLQ/reporting support theo worker/plugin version, source record tracing |
| Source failures | Source-specific retries, poison-row handling, snapshot/CDC resume semantics |
| Infrastructure failures | Broker/network/auth/downstream availability; DLQ không mặc định xử lý được |
| Observability | Alerts, skipped/error counters, task failure age, ownership |

`errors.tolerance=none` là fail-fast; có thể đúng nếu operator recovery đạt SLO.
Với `all`, mô tả record nào sẽ bị skip, lưu ở đâu và recover thế nào. Missing sink DLQ có thể
là data-loss gap, nhưng cần xác định alternate durable handling và supported error stage.
`errors.log.include.messages` có thể lộ payload/PII; không tự bật full record logging.

## Serialization và transformations

Kiểm tra converter của key/value độc lập, schemas.enable chỉ nơi converter hỗ trợ,
Registry endpoint/auth, wire framing, subject naming và converter overrides từ worker.
Đọc thứ tự SMT + predicates và cách transform key/tombstone/schema; null handling quan trọng
với compacted topics/CDC deletes. StringConverter không sai chỉ vì payload trông giống JSON.

## Parallelism và delivery

Source connector task model do plugin quyết định; `tasks.max` không ép single-task source song song.
Sink tasks còn bị partitions/upstream assignment/downstream quotas chặn. Kiểm tra worker capacity.
Review connector-specific timeouts/retries, offset flush, duplicate semantics, idempotent sink
upsert và failure recovery. Không suy exactly-once chỉ từ bật một producer property.

## Validation và thay đổi

Validate bằng plugin schema đúng version, kể cả missing plugin/config provider và override policy.
Một số plugin validate có network calls; phân biệt field validation với harmless local parsing.
Không PUT config/restart task chỉ để kiểm tra. Nếu user yêu cầu fix/deploy, chuẩn bị minimal diff,
scope affected tasks, offset/state implications và verification trước khi thực thi trong quyền cho phép.

[Kafka Connect user guide](https://docs.confluent.io/platform/current/connect/userguide.html).
Đọc thêm plugin documentation đúng connector class/version; framework guide không đủ cho mọi plugin.
