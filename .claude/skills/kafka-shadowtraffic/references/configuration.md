# ShadowTraffic configuration guide

## Minimal finite plain-JSON fixture

Ví dụ minh họa cần thay broker/topic/image theo test environment; không phải config của cluster thật.

```json
{
  "generators": [{
    "connection": "kafka",
    "topic": "test.orders.created",
    "key": "customer-1",
    "value": {"customerId": "customer-1", "status": "CREATED"},
    "localConfigs": {"maxEvents": 100, "throttleMs": 500}
  }],
  "connections": {
    "kafka": {
      "kind": "kafka",
      "producerConfigs": {
        "bootstrap.servers": "kafka:19092",
        "key.serializer": "org.apache.kafka.common.serialization.StringSerializer",
        "value.serializer": "io.shadowtraffic.kafka.serdes.JsonSerializer"
      }
    }
  }
}
```

## Wire format mapping

| Format | Serializer suffix/full class |
|---|---|
| String | `org.apache.kafka.common.serialization.StringSerializer` |
| Plain JSON | `io.shadowtraffic.kafka.serdes.JsonSerializer` |
| Avro | `io.confluent.kafka.serializers.KafkaAvroSerializer` |
| JSON Schema | `io.confluent.kafka.serializers.json.KafkaJsonSchemaSerializer` |
| Protobuf | `io.confluent.kafka.serializers.protobuf.KafkaProtobufSerializer` |

Registry-backed formats cần Registry config/auth và schemas/references đúng strategy. Check selected
image có hỗ trợ format/generator/config keys; không suy từ serializer class name rằng mọi payload shape chạy được.

## Generator selection

Schema type/constraints trước, semantic field name sau. UUID chỉ cho string phù hợp; enum dùng values
thực trong schema; decimal/timestamp/date cần đúng representation và unit. Null khác missing field.
Với các trường phụ thuộc nhau, reuse variable/reference bằng cơ chế có thật của version đang dùng;
không generate key và entity ID độc lập. Verify first/last mẫu và null/enum/bounds coverage.
Ưu tiên functions đơn giản đã xác minh; lookup/state machine phức tạp cần vendor examples/lint.

## Docker/network/license

Pin image version/digest được project chọn. Mount config read-only; dùng network alias/listener
đã được broker advertise. Nếu Kafka trên host Mac/Windows, xác minh advertised endpoints từ trong
container, không chỉ bootstrap connectivity. Trong shared network, Registry cũng phải có internal URL.

License env template gồm LICENSE_ID, LICENSE_EMAIL, LICENSE_ORGANIZATION, LICENSE_EDITION,
LICENSE_EXPIRATION, LICENSE_SIGNATURE theo image contract. Không log license values; file thật untracked.
Không giả định `${VAR}` tự được expand trong JSON: dùng đúng env generator/secret facility của version
hoặc render file runtime ngoài git khi cần; đánh dấu placeholder chưa được resolve.

## Validation levels

Parse JSON → vendor `--action lint --config ...` theo selected image → optional isolated smoke run.
Lint cần prerequisites đúng version; nếu thiếu Docker/license thì ghi chưa chạy, không invent pass.
Smoke run cần finite count/deadline và kiểm sample với serializer/schema thật. Dừng khi đạt budget.

[ShadowTraffic Kafka connection docs](https://docs.shadowtraffic.io/connections/kafka/) và
[ShadowTraffic quickstart](https://docs.shadowtraffic.io/overview/quickstart/).
Tra lại config keys theo image version trước khi đưa run command copy-paste.
