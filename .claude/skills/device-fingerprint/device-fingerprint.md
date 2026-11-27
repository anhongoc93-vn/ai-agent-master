# /device-fingerprint — Device Fingerprinting (FingerprintJS + Go)

> Activate: khi user muốn thêm device fingerprinting vào một project Go + React.
> Stack: FingerprintJS (client) + Go/Gin (server) + Redis (rate limit).

---

## When to Trigger

- User nói: "thêm fingerprint", "chặn multi-account", "rate limit bypass", "abuse detection"
- Task liên quan: brute-force protection, referral fraud, per-device resource gate

---

## Architecture

```
Browser
  └─ FingerprintJS load 1 lần → visitorId (stable, unique per device)
  └─ Axios interceptor gắn X-Visitor-ID header vào mọi request (non-blocking)

Go Backend
  └─ FingerprintMiddleware() đọc X-Visitor-ID → set vào gin context
  └─ Fallback: "fb_" + sha256(IP + User-Agent)[:8] nếu header vắng
  └─ Handler dùng visitorId thay vì chỉ dùng IP cho rate limit
```

**Design rules:**
- visitorId là **optional signal** — không bao giờ block request khi thiếu header
- Không lưu visitorId vào DB — Redis đủ, TTL tự cleanup
- Không dùng visitorId làm auth identifier — chỉ là lớp phòng thủ thêm
- Advanced user có thể spoof header — không tin 100%, dùng kết hợp với IP

---

## Step 1 — Frontend: Install + Cache

```bash
npm install @fingerprintjs/fingerprintjs
```

**`src/utils/fingerprint.js`** — load 1 lần, concurrent-safe:

```js
import FingerprintJS from '@fingerprintjs/fingerprintjs'

let cachedVisitorId = null
let loadPromise = null

export async function getVisitorId() {
  if (cachedVisitorId) return cachedVisitorId
  if (!loadPromise) {
    loadPromise = FingerprintJS.load()
      .then((fp) => fp.get())
      .then((result) => { cachedVisitorId = result.visitorId; return cachedVisitorId })
      .catch(() => null)  // never block the app
  }
  return loadPromise
}
```

**Axios interceptor** — interceptor phải là `async`:

```js
import { getVisitorId } from '../utils/fingerprint'

api.interceptors.request.use(async (config) => {
  // ... existing auth/token logic ...

  const visitorId = await getVisitorId()
  if (visitorId) config.headers['X-Visitor-ID'] = visitorId
  return config
})
```

> Nếu interceptor hiện tại là sync → đổi thành `async`. axios tự resolve Promise trả về từ interceptor.

---

## Step 2 — Backend: Middleware

**`internal/middlewares/fingerprint.go`**:

```go
package middlewares

import (
    "crypto/sha256"
    "encoding/hex"
    "github.com/gin-gonic/gin"
)

const VisitorIDKey = "visitor_id"

func FingerprintMiddleware() gin.HandlerFunc {
    return func(c *gin.Context) {
        visitorId := c.GetHeader("X-Visitor-ID")
        if visitorId == "" {
            visitorId = fallbackFingerprint(c)
        }
        c.Set(VisitorIDKey, visitorId)
        c.Next()
    }
}

func GetVisitorID(c *gin.Context) string {
    if v, exists := c.Get(VisitorIDKey); exists {
        return v.(string)
    }
    return fallbackFingerprint(c)
}

func fallbackFingerprint(c *gin.Context) string {
    data := c.ClientIP() + c.GetHeader("User-Agent")
    hash := sha256.Sum256([]byte(data))
    return "fb_" + hex.EncodeToString(hash[:8])
}
```

**`internal/routers/router.go`** — wire trước mọi route:

```go
func Setup(r *gin.Engine) {
    r.Use(middlewares.FingerprintMiddleware()) // ← đầu tiên
    // ...
}
```

---

## Step 3 — Use Case A: Rate Limit Bypass Prevention

**Vấn đề**: Rate limit theo IP bị bypass bằng cách đổi IP (VPN, mobile data).

**Fix**: Dùng visitorId làm Redis key thay vì IP.

```go
// Controller
visitorID := middlewares.GetVisitorID(c)
attempts, _ := repo.GetAttempts(resourceID, visitorID)
if attempts >= MAX_ATTEMPTS {
    ttl, _ := repo.GetLockoutTTL(resourceID, visitorID)
    c.JSON(423, gin.H{"error": "LOCKED_OUT", "retry_after_seconds": int(ttl.Seconds())})
    return
}

// Repo — Redis key pattern
func GetAttempts(resourceID, visitorID string) (int64, error) {
    key := "attempts:" + resourceID + ":" + visitorID
    val, _ := global.RDB.Get(ctx, key).Int64()
    return val, nil
}

func IncrAttempts(resourceID, visitorID string, ttl time.Duration) int64 {
    key := "attempts:" + resourceID + ":" + visitorID
    count, _ := global.RDB.Incr(ctx, key).Result()
    if count == 1 { global.RDB.Expire(ctx, key, ttl) }
    return count
}

func ResetAttempts(resourceID, visitorID string) {
    global.RDB.Del(ctx, "attempts:"+resourceID+":"+visitorID)
}
```

---

## Step 4 — Use Case B: Multi-account Abuse Detection

**Vấn đề**: User tạo nhiều account từ cùng thiết bị để farm referral rewards.

**Fix**: Lưu visitorId khi register, skip reward nếu device đã có account.

```go
// Repo
func SetDeviceRegistered(visitorID, userID string) {
    global.RDB.Set(ctx, "device_registered:"+visitorID, userID, 30*24*time.Hour)
}

func IsDeviceRegistered(visitorID string) bool {
    exists, _ := global.RDB.Exists(ctx, "device_registered:"+visitorID).Result()
    return exists > 0
}

// Service — khi register
if visitorID != "" {
    go repo.SetDeviceRegistered(visitorID, user.ID)
}

// Service — khi grant referral reward
func GrantReferralReward(referrerID, newUserID, visitorID string) {
    if visitorID != "" && repo.IsDeviceRegistered(visitorID) {
        return // cùng device đã có account — skip
    }
    // ... grant reward ...
}
```

---

## Step 5 — Use Case C: Per-device Usage Tracking (Analytics)

**Vấn đề**: Theo dõi usage per device để detect abuse pattern.

> ⚠️ **Cảnh báo shared device**: KHÔNG dùng device count làm hard gate cho content creation — nhiều user dùng chung thiết bị (gia đình, công ty) → false positive. Chỉ dùng để analytics hoặc cho resource có rủi ro abuse rõ ràng (vd: registration).

```go
// Track sau khi action thành công — goroutine, không block
if visitorID != "" {
    go repo.IncrDeviceUsage(visitorID, todayUTC())
}

// Repo
func IncrDeviceUsage(visitorID, date string) {
    key := "device_usage:" + visitorID + ":" + date
    count, _ := global.RDB.Incr(ctx, key).Result()
    if count == 1 { global.RDB.Expire(ctx, key, 25*time.Hour) }
}

func GetDeviceUsage(visitorID, date string) int {
    val, _ := global.RDB.Get(ctx, "device_usage:"+visitorID+":"+date).Int()
    return val
}

func todayUTC() string { return time.Now().UTC().Format("2006-01-02") }
```

---

## Redis Keys

| Key pattern | TTL | Mục đích |
|---|---|---|
| `attempts:<resourceId>:<visitorId>` | Tuỳ use case (vd: 5–30 phút) | Rate limit / brute-force lockout |
| `device_registered:<visitorId>` | 30 ngày | Detect multi-account per device |
| `device_usage:<visitorId>:<date>` | 25 giờ | Analytics — không dùng làm hard gate |

---

## Adapter Rules — Những gì PHẢI đổi khi clone

| Item | Đổi sang |
|---|---|
| Package import path | `<your-app>/internal/middlewares` |
| `global.RDB` | Redis client của app mới |
| Resource prefix trong key | đặt prefix phù hợp với resource của app |
| Reward logic trong Use Case B | reward function của app mới |
| Axios file path | đường dẫn axios instance của app mới |
| FP utility path | đường dẫn utilities của app mới |

## Những gì KHÔNG cần đổi

- Toàn bộ middleware Go code (generic — không có gì app-specific)
- `loadPromise` singleton pattern (frontend)
- Fallback fingerprint logic (`fb_` prefix)
- Redis key structure
- TTL values (đã được test trên production)

---

## Clone Checklist

```bash
# 1. Frontend
cp <ref-frontend>/src/utils/fingerprint.js → <new-app>/src/utils/fingerprint.js
# Sửa: không cần đổi gì

# 2. Backend
cp <ref-backend>/internal/middlewares/fingerprint.go → <new-app>/internal/middlewares/
# Sửa: package import path

# 3. Wire middleware
# Thêm vào router.go: r.Use(middlewares.FingerprintMiddleware())
# Thêm trước mọi middleware khác (kể cả auth)

# 4. Axios interceptor
# Thêm getVisitorId() + X-Visitor-ID header vào request interceptor hiện có
# Đổi interceptor thành async nếu chưa phải

# 5. Use cases — chọn theo nhu cầu
# A. Rate limit: thay IP bằng visitorID trong Redis key
# B. Multi-account: SetDeviceRegistered khi register + IsDeviceRegistered khi grant reward
# C. Analytics: IncrDeviceUsage sau action thành công (goroutine)
```

---

## Test Checklist

```bash
# Test A — Rate limit không bypass được bằng IP
curl -X POST /api/<endpoint> -H "X-Visitor-ID: test-device-1"  # repeat 5x → 423
# Đổi IP → vẫn 423 vì same visitorId

# Test B — Referral skip cùng device
redis-cli SET device_registered:test-device-1 existing-user-id
# Register account mới với X-Visitor-ID: test-device-1 → reward bị skip

# Test C — Verify X-Visitor-ID header có trên prod
# Dùng browser DevTools → Network → any API request → Request Headers
# Phải thấy: x-visitor-id: <32-char hex>
# Prefix "fb_" = fallback (FingerprintJS chưa load hoặc bị block)
```

---

## Security Checklist

- [ ] Fallback hoạt động khi header vắng (không return 400)
- [ ] visitorId không được log ở level INFO (tránh PII exposure)
- [ ] Redis TTL set đúng — không để key sống mãi
- [ ] Device gate chỉ dùng cho registration/reward, không cho content creation
- [ ] Interceptor không throw exception khi FP fail (`.catch(() => null)`)

---

## Anti-patterns

- Block request khi không có X-Visitor-ID → fallback về IP hash, không từ chối
- Dùng `device_usage >= N` làm hard gate cho content → false positive shared device
- Lưu visitorId vào DB → Redis đủ, TTL tự cleanup
- Trust visitorId 100% → advanced user có thể spoof header
- Interceptor sync → `getVisitorId()` là async, interceptor phải async
- Load FingerprintJS nhiều lần → dùng `loadPromise` singleton

