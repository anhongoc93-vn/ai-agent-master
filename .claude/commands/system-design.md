# /system-design — Giải bài toán thiết kế hệ thống (4-step + multi-agent)

> **Trigger**: user muốn thiết kế / mổ xẻ / mở rộng một hệ thống ứng dụng — "thiết kế cái X",
> "app tôi chịu tải thế nào", "scale cái này ra sao", "thiết kế chat/feed/payment/rút gọn URL...",
> hoặc gỡ một bài toán kiến trúc cụ thể.
> **Nền tảng**: framework 4 bước chuẩn ngành + thư viện pattern cho ~21 loại hệ thống thật.
> **Cốt lõi**: dùng [[multi-agent]] để **chia tách agent** — mỗi component/mối lo một agent chạy
> song song, rồi tổng hợp. Xuất ra 1 design doc.
> Thư viện pattern đầy đủ (deep-dive từng loại hệ thống): [[system-design-patterns]].

---

## 0. Khi nào dùng

- Thiết kế hệ thống mới từ đầu (greenfield) hoặc mở rộng hệ thống đang có.
- Gỡ 1 bài toán kiến trúc: bottleneck, scale, chọn DB/cache/queue, data model, API.
- Ước lượng tải (QPS/storage) trước khi build.
- **KHÔNG cần** cho việc nhỏ trong 1 file/1 hàm → làm trực tiếp, đừng dựng cả framework.

---

## 1. Phương pháp — 4 bước

| Bước | Thời lượng* | Làm gì |
|---|---|---|
| **1. Hiểu bài toán + chốt phạm vi** | 3–10' | Hỏi clarifying questions, tách **functional** vs **non-functional** requirements, ghi rõ giả định. **Không nhảy vào giải pháp sớm.** |
| **2. High-level design + chốt hướng** | 10–15' | Vẽ box diagram (client → API → cache → DB → CDN → queue), phác **API**, **data model**, và **back-of-envelope** (§4) để chắc chắn đỡ được tải. |
| **3. Deep dive** | 10–25' | Đào sâu các component quan trọng nhất, tìm bottleneck, đề xuất fix. **Chỗ này chia tách agent (§2).** |
| **4. Wrap-up** | 3–5' | Tổng hợp, nêu bottleneck còn lại, trade-off, kế hoạch scale (1M → 10M user), xử lý lỗi/failover. |

\* Tỷ lệ theo phiên 45'; giữ nguyên tỷ lệ cho việc thật (chốt scope trước, deep-dive chiếm phần lớn).

**Dos:** hỏi trước khi giải · nói ra suy nghĩ · ưu tiên component then chốt · linh hoạt đổi hướng.
**Don'ts:** thiết kế khi chưa hiểu yêu cầu · im lặng làm một mạch · over-engineer.

---

## 2. Chia tách agent — multi-agent orchestration (lõi của command này)

Tuân theo [[multi-agent]] (**cap 5 agent song song**). Không phải bài nào cũng fan-out — chỉ chia
khi có ≥3 mối-lo/component độc lập cần đào sâu song song.

```
Phase A — RESEARCH (tùy chọn, dùng Explore)
  Bài toán đụng codebase/domain lạ → spawn Explore agent khảo sát:
  "hệ thống hiện tại lưu data thế nào", "API nào đang có", "traffic pattern".
  → 1 message, các Explore call độc lập chạy song song. Trả kết luận, không dump file.

Phase B — HIGH-LEVEL (tự làm, KHÔNG fan-out)
  Bước 1 + 2: hiểu yêu cầu → high-level design → back-of-envelope.
  Từ high-level, liệt kê N component/mối-lo quan trọng nhất cần deep-dive.

Phase C — DEEP DIVE (fan-out, cap 5)  ← đây là "chia tách agent"
  Mỗi agent nhận 1 scope rõ ràng, trả về: thiết kế component + bottleneck + trade-off.
  Chia theo mối-lo (chọn cái nào có trong bài, tối đa 5):
    • Data      — storage engine (SQL/NoSQL), data model, partition/sharding key, index
    • Traffic   — API contract, load balancer, cache (đọc/ghi), CDN, rate limit
    • Scale     — bottleneck ở đâu, hot partition/celebrity, fan-out push vs pull
    • Reliability — replication, failover, consistency (CAP), idempotency, retry/DLQ
    • Security & Cost — auth, mã hoá, ước lượng chi phí storage/băng thông

Phase D — SYNTHESIS (tự làm)
  Gom kết quả các agent → khử mâu thuẫn (vd agent Data chọn NoSQL nhưng Reliability cần
  transaction) → chốt 1 thiết kế thống nhất → viết design doc (§8).
```

> **Quy tắc:** mỗi agent 1 scope + prompt "trả kết luận thiết kế, không dump code". Component phụ
> thuộc nhau (data model quyết định API) → làm tuần tự, đừng chia song song. > 5 mối-lo → gộp batch ≤5.

---

## 3. Discovery — clarifying questions (Bước 1)

Hỏi trước, tách 2 loại yêu cầu. Mẫu (điều chỉnh theo app):

**Functional (hệ thống *làm gì*):**
- Tính năng cốt lõi nào quan trọng nhất? (đừng ôm hết)
- Web / mobile / cả hai? Có client đặc thù không?
- Input/output chính là gì? (post, message, transaction, file...)

**Non-functional (hệ thống *chịu được gì*):**
- Quy mô: bao nhiêu user (DAU/MAU)? đọc-nhiều hay ghi-nhiều?
- Độ trễ mục tiêu (p99)? Availability mấy "nines"?
- Consistency: mạnh (tiền, booking) hay eventual (feed, like) chấp nhận được?
- Data giữ bao lâu? Có ràng buộc pháp lý/region không?

Ghi rõ **giả định** (viết ra) → mọi tính toán sau bám vào đó.

---

## 4. Back-of-envelope cheat sheet

**Latency numbers (nhớ tương đối):** L1 0.5ns · RAM 100ns · SSD random read 150µs ·
round-trip trong datacenter 500µs · HDD seek 10ms · inter-region 150ms.
→ RAM nhanh, disk chậm; tránh disk seek; nén trước khi truyền qua internet.

**Availability (nines) — downtime/năm:** 99% ≈ 3.65 ngày · 99.9% ≈ 8.8 giờ · 99.99% ≈ 52 phút ·
99.999% ≈ 5.3 phút. Cloud thường cam kết ≥ 99.9%.

**Công thức thường dùng:**
```
DAU        = MAU × tỉ lệ active
Write QPS  = DAU × (số action/user/ngày) / 86400
Peak QPS   = Write QPS × 2~3
Read QPS   = Write QPS × (tỉ lệ đọc/ghi, vd 100:1)
Storage/ngày = DAU × action × size mỗi bản ghi × (tỉ lệ có media)
Storage 5y  = Storage/ngày × 365 × 5
Cache size  = 20% dữ liệu nóng (quy tắc 80/20)
```
Mẹo: làm tròn (99987/9.1 ≈ 100000/10) · **ghi giả định** · **luôn ghi đơn vị** (5MB, không phải 5).

---

## 5. Scaling ladder — 0 → hàng triệu user

Leo dần, chỉ thêm khi cần:
```
1 server (web+db+cache)
  → tách DB ra server riêng
  → Load Balancer + nhiều web server (horizontal, không vertical)
  → DB replication (master ghi / slave đọc)
  → Cache tier (đọc nhiều ghi ít; LRU; TTL; tránh SPOF)
  → CDN cho static (ảnh/CSS/JS)
  → Web tier stateless (session ra store chung → auto-scale)
  → Multi-datacenter (GeoDNS)
  → Message Queue (tách đồng bộ → bất đồng bộ)
  → DB sharding (chia theo key phân bố đều)
  → Logging / Metrics / Automation
```
**5 takeaway:** web tier stateless · redundancy mọi tầng · cache + CDN · shard tầng data ·
decouple bằng queue.

---

## 6. Building blocks — hộp công cụ

| Công cụ | Giải bài toán | Khi dùng |
|---|---|---|
| **Rate limiter** | chặn abuse/quá tải | token/leaky bucket, sliding window; đặt ở gateway · [[device-fingerprint]] |
| **Consistent hashing** | thêm/bớt node không reshuffle toàn bộ | phân phối request/data qua N node co giãn |
| **Key-Value store** | lưu phân tán, low-latency | CAP: chọn C hay A; quorum; vector clock; Merkle tree |
| **Unique ID** | id duy nhất, sắp theo thời gian, phân tán | **Snowflake** (timestamp+machine+seq); tránh UUID nếu cần sort |
| **Replication** | HA + đọc song song | master-slave; promote slave khi master chết |
| **Sharding** | data vượt 1 server | chọn shard key đều; coi chừng hot/celebrity; khó join → de-normalize |
| **Cache** | giảm tải DB | cache-aside; TTL; eviction LRU; consistency |
| **CDN** | static gần user | ảnh/video/JS; invalidate khi update; fallback origin |
| **Message queue** | tách đồng bộ, buffer tải | producer/consumer; topic/partition/consumer-group · [[rabbitmq]] |

---

## 7. Pattern catalog — app-type → thiết kế đã có sẵn

Bài toán của user thường khớp 1 pattern dưới đây → mượn xương sống, đừng phát minh lại.
**Deep-dive đầy đủ từng loại** (requirements, API, data model, bottleneck, trade-off): [[system-design-patterns]].

| Loại app | Xương sống thiết kế |
|---|---|
| Rút gọn URL | hash/base62 + KV store + cache + 301/302 |
| Web crawler | BFS frontier + politeness + dedup URL |
| Notification | provider (APNS/FCM/SMS/email) + queue + retry + dedup · [[rabbitmq]] |
| News feed | fan-out **push** (ghi sẵn) vs **pull** (đọc mới tính); hybrid cho celebrity |
| Chat / messaging | **WebSocket** + presence + message store + service discovery |
| Search autocomplete | **Trie** + cache prefix + cập nhật offline |
| Video (YouTube) | upload → transcode pipeline + object storage + CDN streaming |
| Drive / file sync | block storage + metadata DB + delta sync + dedup |
| Proximity / maps | **geohash / quadtree** + geo index |
| Distributed queue | topic/partition/broker + consumer group + retention |
| Metrics / alerting | time-series DB + pull/push + rule eval + alert · [[monitoring]] [[observability]] |
| Ad click aggregation | stream + exactly-once + lambda/kappa; late events |
| Booking (hotel/vé) | **idempotency key** + inventory lock + tránh double-book |
| Email service | SMTP + queue + gửi/nhận scale riêng |
| Object storage (S3) | bucket + object + versioning + immutability |
| Leaderboard | Redis **sorted set** (ZADD/ZRANK); shard theo range |
| Payment | pay-in/pay-out flow + **idempotency** + reconciliation + ledger · [[payment-gateway]] |
| Digital wallet | double-entry ledger + strong consistency + audit |
| Stock exchange | **matching engine** + order book + sequencer + độ trễ cực thấp |

> Không khớp hoàn toàn? Ghép mảnh: hầu hết app = (feed hoặc chat) + notification + payment + search.

---

## 8. Output — Design Doc (xuất ra file `.md`)

Xuất `system-design-<app>.md` theo khung:

```markdown
# System Design — <App>

## 1. Requirements
- Functional: ...
- Non-functional: scale (DAU, đọc/ghi), latency p99, availability, consistency
- Giả định: ... (ghi rõ)

## 2. Back-of-envelope
QPS (write/peak/read) · Storage (ngày/5 năm) · Cache size · số server

## 3. High-level design
- Sơ đồ (mermaid flowchart): client → LB → API → cache → DB → queue → CDN
- API chính (method, path, in/out)
- Data model (bảng/collection, khoá, shard key)

## 4. Deep dive  (tổng hợp từ các agent §2)
- Data: storage engine + model + sharding + index
- Traffic: cache strategy + CDN + rate limit
- Scale: bottleneck + fix (fan-out, hot partition...)
- Reliability: replication + failover + consistency + idempotency
- Security & cost: auth + mã hoá + ước lượng chi phí

## 5. Bottlenecks & trade-offs
- Điểm nghẽn còn lại + cách giãn 1M → 10M
- Trade-off đã chọn (CAP, push vs pull, SQL vs NoSQL) + lý do

## 6. Rollout
- Bắt đầu tối giản (scaling ladder) → thêm tầng khi cần
- Liên kết: [[monitoring]] [[cicd]] [[docker]] [[auth-flow]] [[db-index]]
```

Vẽ sơ đồ đẹp hơn khi cần → dùng [[diagram-design]].

---

## 9. Anti-patterns

- **Nhảy vào giải pháp trước khi chốt yêu cầu** → hỏi clarifying + tách functional/non-functional trước.
- **Over-engineer từ ngày đầu** — dựng multi-datacenter cho app 1000 user. Leo scaling ladder theo nhu cầu.
- **Fan-out agent khi bài nhỏ** — 1 component thì làm thẳng, đừng spawn (cap 5, chỉ chia khi ≥3 mối-lo độc lập).
- **Agent con dump nguyên file thay vì kết luận** → prompt rõ "trả thiết kế + bottleneck, không dump code".
- **Không ước lượng** rồi chọn DB/cache theo cảm tính → luôn back-of-envelope trước (§4).
- **Chọn NoSQL cho dữ liệu cần transaction** (payment/booking) → strong consistency thì SQL/ledger.
- **UUID cho id cần sort theo thời gian** → Snowflake.
- **Shard key phân bố lệch** → hot partition / celebrity problem. Chọn key đều, tách shard cho celebrity.
- **Bỏ idempotency ở payment/booking/webhook** → double-charge / double-book. Luôn idempotency key.
- **Fan-out push cho user có hàng triệu follower** → nghẽn. Hybrid push/pull.

---

## 10. Checklist trước khi chốt

```
- [ ] Đã tách functional vs non-functional + ghi giả định
- [ ] Back-of-envelope: QPS peak, storage 5y, cache size, số server
- [ ] High-level: sơ đồ + API + data model + shard key
- [ ] Đã chia agent đúng (chỉ khi ≥3 mối-lo; cap 5) và tổng hợp khử mâu thuẫn
- [ ] Mỗi trade-off lớn (CAP, SQL/NoSQL, push/pull) có lý do
- [ ] Bottleneck + kế hoạch 1M→10M + failover
- [ ] Consistency đúng loại (mạnh cho tiền/booking, eventual cho feed/like)
- [ ] Idempotency ở mọi flow tiền/booking/webhook
- [ ] Xuất system-design-<app>.md
```

---

## Liên quan

- Multi-agent fan-out: [[multi-agent]] · Sơ đồ đẹp: [[diagram-design]]
- Thư viện pattern deep-dive từng loại hệ thống: [[system-design-patterns]]
