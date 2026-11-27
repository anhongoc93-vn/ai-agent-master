---
name: kafka-security-audit
description: Audit Kafka authentication, TLS, authorization ACL/RBAC, listener exposure và quản lý secrets từ code/config hoặc live metadata. Dùng khi kiểm tra SASL, chứng chỉ, quyền topic/group hay bảo mật trước deploy. Không tự cấp quyền, xoay credentials hoặc đổi chứng chỉ.
license: MIT
metadata:
  source: https://github.com/lensesio/agentic-engineering-for-apache-kafka/tree/8cee08b1681c38c1daef956ce8b3d9c515fde765/skills/kafka-security-audit
---

# Kafka Security Audit

## Workflow

- [ ] Xác định tier, network exposure, principal và môi trường đang deployed; tier chưa rõ ghi unknown.
- [ ] Scan config/path có liên quan, không in secret values; đọc [security-checks.md](references/security-checks.md).
- [ ] Kiểm tra authn/TLS/hostname verification, broker listeners và inter-broker/controller path phù hợp.
- [ ] Đánh giá ACL/RBAC theo application principal, resource pattern và thao tác cần thiết.
- [ ] Kiểm tra Schema Registry/Connect/admin surfaces và secret injection nếu thuộc pipeline.
- [ ] Báo findings với bằng chứng đã che giá trị nhạy cảm, risk, confidence và remediation.

Khám phá tool thật; environment health không đủ xác minh TLS hay ACL. Khi thiếu quyền đọc ACL,
ghi authorization `unverified`, không kết luận “missing ACL”. Client dùng PLAINTEXT không chứng minh
mọi listener của broker đều PLAINTEXT. Giữ ranh giới static/live.

## Phân biệt quan trọng

- TLS encryption, client authentication và authorization là ba kiểm tra riêng.
  `SSL` có thể dùng mTLS; không có SASL không đồng nghĩa không có authentication.
- PLAIN có TLS không mặc định yếu; PLAIN không TLS có nguy cơ lộ credential.
- Local isolated dev có thể chủ ý không auth. Secret thật hardcode vẫn là finding ở mọi tier.
- Tên biến password/token không chứng minh có secret; kiểm tra value type/reference và nơi được sử dụng.
- `.gitignore` không bỏ tracking file đã commit. Kiểm tra tracked filenames mà không in nội dung.
- Với secret đã lộ: báo path/key và phạm vi, đề xuất revoke/rotate; không thử đăng nhập bằng secret tìm thấy.

## Đầu ra

`Control | Scope/source | Observed state | Risk + confidence | Remediation | Verify`

Bao gồm coverage theo authn/TLS/authz/secrets/network. Không tuyên bố “secure” hoặc “không có secrets”
ngoài phạm vi scan. Không tự đọc toàn bộ lịch sử git khi yêu cầu chỉ review diff/config hiện tại.

Ví dụ: “Kiểm tra Kafka security production” nhưng chỉ có `.env.example` → chỉ nhận xét cấu hình
mẫu, không kết luận credentials thật đang bị lộ hoặc cluster chưa bật auth.

Đánh giá hành vi: [test-cases.md](references/test-cases.md).
