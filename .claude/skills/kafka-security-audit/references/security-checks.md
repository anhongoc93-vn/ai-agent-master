# Kafka security controls

## Evidence collection

Tìm filenames/property keys trước; khi cần xem config, redact inline secret ngay tại nguồn output.
Tránh `cat .env`, dump toàn bộ connector config hoặc đưa token vào command arguments/chat.
Trong report dùng `path:line`, key name và `redacted`; certificate fingerprints/expiry là metadata,
private key và credential values không phải bằng chứng cần công bố.

| Surface | Kiểm tra | Evidence không đủ |
|---|---|---|
| Listener/network | bind/exposure, security protocol map, advertised routes, network policy | Một bootstrap hostname không mô tả mọi listener |
| Authentication | mTLS hoặc SASL theo policy, principal mapping, valid trust chain | Không thấy sasl.mechanism ở một file chưa chứng minh anonymous access |
| Encryption | client/broker/inter-broker transport và hostname verification | Cổng 9093 hoặc tên biến SSL không chứng minh TLS đang negotiated |
| Authorization | effective principal, literal/prefixed resources, group/topic/cluster rights | Tool 403 không chứng minh ACL không tồn tại |
| Secrets | secret provider references, tracked paths, logs/CI injection | Password placeholder hoặc env-var reference không là leaked secret |
| Registry/Connect | riêng authn/authz/TLS, plugin management/admin exposure | Secured Kafka không tự secure hai control planes này |

## Config families

Java: `security.protocol`, `sasl.mechanism`, `sasl.jaas.config`, `ssl.*`, endpoint identification.
librdkafka: cùng mục đích nhưng khác property/value support, ví dụ certificate file/truststore API.
Kubernetes/operator: Secret refs, listeners, authentication/authorization specs và network policies.
Managed service: API keys/RBAC/IAM và network access policy riêng. Không coi thiếu file ACL là thiếu authz.

Chỉ đọc secret reference khi đủ; không retrieve secret value để xác minh “tồn tại” nếu không cần.
Không thử credentials phát hiện trong source vào broker/external service.

## Least privilege review

Map principal → application → topic patterns/group IDs → needed produce/consume/admin operations.
Wildcard ACL là risk theo exposure và tenant model; cần xem deny precedence, inherited RBAC,
service identities và authorizer semantics trước khi đưa remediation. Kiểm tra create-topic/schema
permissions nếu app chỉ cần produce/consume. Dùng effective permission evidence khi có.

## Calibration

Phân biệt dev local loopback với dev broker exposed publicly; tier “dev” không tự hạ mọi risk.
Unknown tier/exposure được ghi rõ, đưa khuyến nghị có điều kiện thay vì khẳng định production.
Nếu có real credential đã commit, đề xuất rotate/revoke và xử lý history theo scope riêng;
xóa một dòng code không làm credential cũ hết hiệu lực.

Verification cần chứng minh handshake/authz thực tế bằng identity được phép và test resource đã rõ,
không brute force, không thay ACL/chứng chỉ ngoài yêu cầu audit.
