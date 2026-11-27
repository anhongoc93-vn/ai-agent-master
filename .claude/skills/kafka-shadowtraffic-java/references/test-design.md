# Java/Testcontainers test design

## Version alignment

Đọc build + lock/BOM + Java version trước. KafkaContainer class/package và module artifact thay theo
Testcontainers major version; dùng API tương ứng và image supported, không ghép template từ hai majors.
Giữ Maven/Gradle wrapper hiện có; add test-scoped dependencies tối thiểu, tránh duplicate BOM/version.

## Network contract

JVM host code → `kafka.getBootstrapServers()`.
ShadowTraffic/Schema Registry container → registered internal Kafka listener trên shared Network.
Trong API hỗ trợ, có thể đăng ký additional listener kiểu `.withListener("kafka:19092")` rồi dùng
đúng endpoint đó cho container peers. Verify advertised broker metadata trả addresses có thể route.
`.withNetworkAliases("kafka")` riêng lẻ không cấu hình listener/advertised listeners.

## Startup sequence

1. Start network/Kafka; đợi metadata/Admin API sẵn sàng.
2. Create isolated test topic với partitions/RF phù hợp single-node test.
3. Start Registry nếu cần; đợi HTTP health/readiness; register fixture schemas/references đúng thứ tự.
4. Start application/consumer under test; xác định subscription/assignment readiness khi contract cần.
5. Start ShadowTraffic với finite config đã adapt; capture redacted output và process exit status.
6. Await business assertions tới deadline; close app/consumers/containers/network cả khi fail.

`dependsOn` chỉ hỗ trợ ordering khi dependencies có readiness strategy đúng.
Finite generator cần one-shot startup/check strategy; không bắt “running liên tục” cho process đã
kết thúc exit 0. Đặt bounded startup/job completion/test deadlines riêng.

## Assertions

Smoke: số records hợp lệ tới Kafka, key/value round trip đúng schema.
Business: chạy actual consumer, kiểm DB/API projection/side effect theo event IDs, duplicate handling,
poison-record behavior và ordering nếu contract yêu cầu. Không gọi smoke là consumer integration coverage.
Với parallel tests dùng run ID + topic/group độc lập; consume earliest chỉ trên isolated fixture topic.
Không assert exact global count nếu topic dùng chung hoặc generator có nhiều outputs ngoài dự kiến.

## Schema fixtures và config

Copy schema cùng references vào test resources; mới Registry sẽ không có subject của cluster nguồn.
Giữ record names/subject strategy, serializer của key/value và semantic constraints.
Standalone ShadowTraffic config giữ nguyên; tạo test-specific resource với internal URLs và count/rate.
Không chép credentials/license từ live cluster sang test resources.

## License và CI

Đọc required license env vars qua environment/CI secrets, fail rõ nếu explicit integration profile
được chạy mà prerequisites thiếu. Có thể dùng opt-in profile theo conventions repo; không silently
skip rồi báo pass end-to-end. Cleanup kể cả generator/Registry startup fail.

Lệnh verification dùng wrapper phù hợp: Maven `./mvnw -Dtest=ClassName test`; Gradle
`./gradlew test --tests package.ClassName` (đổi task nếu repo tách integrationTest).
Báo compile/unit/integration riêng và nguyên nhân chưa chạy; không tự dùng production cluster fallback.

[Testcontainers Kafka module](https://java.testcontainers.org/modules/kafka/) và
[wait/startup strategies](https://java.testcontainers.org/features/startup_and_waits/).
