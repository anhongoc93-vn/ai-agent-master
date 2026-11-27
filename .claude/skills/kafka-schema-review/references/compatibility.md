# Format-specific schema review

## Direction và history

BACKWARD = new reader/old writer; FORWARD = old reader/new writer; FULL = cả hai.
Latest-only check không chứng minh đọc được toàn bộ retained history. Với replay, kiểm tra những
writer versions thật còn tồn tại cùng effective transitive policy và references.

## Avro

| Change | Backward | Forward |
|---|---|---|
| Add field | Reader mới cần default hợp lệ cho old data thiếu field | Reader cũ thường bỏ qua writer field mới |
| Remove field | Reader mới thường bỏ qua writer field cũ | Reader cũ cần default của chính nó cho field writer mới bỏ |
| Rename | Xem name/namespace/reader aliases, không coi tự động an toàn | Kiểm tra riêng với old reader; alias mới không sửa old reader |
| Change type | Áp reader/writer resolution + allowed promotions | Xét hướng ngược, không suy từ backward |

Nullable không tự tương đương có default. Khi dùng null default, kiểm tra union/default resolution
theo Avro library/version. Decimal precision/scale, logical types, enum symbol removal và record
names/references cần check cụ thể bằng implementation được dùng.

## Protobuf

- Wire identity là field number; không tái sử dụng số đã xóa. Reserve numbers/names theo schema policy.
- Kiểm tra type/wire compatibility, cardinality, oneof, enum unknown values, imports/references và
  generated APIs. Binary-compatible có thể vẫn source- hoặc JSON-mapping-breaking.
- Đừng áp Avro default rule máy móc. Dùng compiler/descriptor và Registry checker cho format này.

## JSON Schema

- So tập instances old/new chấp nhận: required, properties, additionalProperties, enum, bounds,
  pattern, oneOf/anyOf và referenced definitions.
- `default` thường là annotation, không tự điền value để thỏa `required`.
- Open/closed content model ảnh hưởng add/remove fields; kết luận từ tên field hay “optional”
  một mình là không đủ. Kiểm tra dialect và validator settings.

## Runtime contract ngoài registry

Đối chiếu monetary units, timestamp units/timezone, identifier meaning, PII/data classification,
key partitioning/compaction, application validation và handling unknown enum fields.
Đề xuất bridge/dual-read hoặc versioned-topic migration khi rollout mixed versions không an toàn.
BACKWARD thường cho phép reader rollout trước writer; FORWARD thường writer trước reader,
nhưng cần kiểm tra mọi consumer, retained history và semantics trước khi chốt sequence.

## Verification evidence

Ghi subject, version IDs, references, effective mode, baseline revision và response từ check-only
API/compiler/serializer tests. Không publish schema để “test compatibility”. HTTP verb POST cho
compatibility-check có thể không mutate; phân loại theo endpoint semantics, không chỉ theo verb.

[Confluent schema evolution](https://docs.confluent.io/platform/current/schema-registry/fundamentals/schema-evolution.html)
và [Avro schema resolution](https://avro.apache.org/docs/current/specification/#schema-resolution).
Đối chiếu tài liệu đúng registry/library đang chạy khi có trường hợp biên.
