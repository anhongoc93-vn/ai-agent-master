# /logging — Structured Logging Best Practices (standalone)

> *"A log you can't search or trust is just noise on disk."*

**Trigger**: khi user muốn thêm/chuẩn hoá logging cho một service — Go/Node/Python/…

Bản **standalone, tự chứa** — dành cho hệ nhỏ chỉ cần logging tốt, KHÔNG cần tracing, Loki/ELK,
queue, hay observability stack. Chỉ cần JSON log ra stdout + request_id là đủ dùng.

> Hệ lớn (có tracing/Loki/RabbitMQ/monitoring) → dùng bản kết hợp
> [`logging-observability.md`](logging-observability.md).

---

## 1. Nguyên tắc cốt lõi

1. **Log là JSON có cấu trúc, một dòng một event** — không `printf`/`console.log`/nối chuỗi. Máy
   parse được, người vẫn đọc được.
2. **Log ra `stdout`/`stderr`, không tự ghi file trong app** — để Docker/hệ điều hành lo. App không
   tự rotate.
3. **Mỗi log đủ ngữ cảnh để hiểu event mà không cần tra thêm** — id, actor, kết quả.
4. **Không bao giờ log secret/PII thô** — redact tại nguồn.
5. **Đúng level, log một lần đúng chỗ** — không log cùng lỗi ở nhiều tầng.
6. **Mọi dòng trong một request mang chung `request_id`** — để gom lại được.

---

## 2. Standard fields — có trong MỌI dòng log

| Field | Ví dụ | Bắt buộc |
|---|---|---|
| `timestamp` (ISO 8601 + tz) | `2026-08-02T10:30:00.123Z` | ✅ |
| `level` | `info` / `warn` / `error` | ✅ |
| `message` | `payment_completed` | ✅ |
| `service` | `payment-api` | ✅ |
| `version` | `1.3.0` | ✅ |
| `env` | `production` | ✅ |
| `request_id` | `req_ab12…` | ✅ (trong request) |
| `caller` | `paymentSvc.go:88` | nên có |
| `latency_ms` | `42` | ở access log |
| `error.type` / `error.stack` | `TimeoutError` / … | ở error log |

> Dữ liệu biến thiên (id, số tiền) là **field**, không nhét vào chuỗi `message`.

---

## 3. Log levels — dùng nhất quán

| Level | Khi nào | ❌ Đừng dùng cho |
|---|---|---|
| `debug` | Chi tiết chẩn đoán, chỉ bật ở dev | Bật tràn ở prod |
| `info` | Sự kiện bình thường, đổi trạng thái ("user_registered") | Mọi dòng vòng lặp |
| `warn` | Bất thường đã xử lý được ("retry 2/3", "fallback") | Lỗi thật |
| `error` | Thất bại ảnh hưởng request hiện tại | Input user sai (trả 4xx thôi) |
| `fatal` | Chết service, cần can thiệp ngay | Lỗi 1 request lẻ |

**Prod mặc định `info`.** Bật `debug` toàn cục ở prod = ngập log + dễ lộ dữ liệu.

---

## 4. Snippet theo stack

### Go — `log/slog` (chuẩn thư viện, Go 1.21+)

```go
package logger

import (
    "context"
    "log/slog"
    "os"
)

type ctxKey string
const RequestIDKey ctxKey = "request_id"

func Init(env, version string) *slog.Logger {
    level := slog.LevelInfo
    if env == "development" {
        level = slog.LevelDebug
    }
    h := slog.NewJSONHandler(os.Stdout, &slog.HandlerOptions{
        Level:     level,
        AddSource: true, // → field "source" (caller)
    })
    l := slog.New(h).With(
        slog.String("service", "payment-api"),
        slog.String("version", version),
        slog.String("env", env),
    )
    slog.SetDefault(l)
    return l
}

func From(ctx context.Context) *slog.Logger {
    l := slog.Default()
    if rid, ok := ctx.Value(RequestIDKey).(string); ok {
        l = l.With(slog.String("request_id", rid))
    }
    return l
}
```

**Gin middleware — access log + request_id:**

```go
func RequestLogger() gin.HandlerFunc {
    return func(c *gin.Context) {
        rid := c.GetHeader("X-Request-ID")
        if rid == "" { rid = uuid.NewString() }
        ctx := context.WithValue(c.Request.Context(), logger.RequestIDKey, rid)
        c.Request = c.Request.WithContext(ctx)
        c.Header("X-Request-ID", rid)

        start := time.Now()
        c.Next()

        logger.From(ctx).Info("http_request",
            slog.String("method", c.Request.Method),
            slog.String("path", c.FullPath()),   // pattern, không phải UUID
            slog.Int("status", c.Writer.Status()),
            slog.Int64("latency_ms", time.Since(start).Milliseconds()),
        )
    }
}
```

### Node — `pino`

```js
import pino from 'pino'

export const log = pino({
  level: process.env.LOG_LEVEL || 'info',
  base: { service: 'payment-api', version: process.env.APP_VERSION, env: process.env.NODE_ENV },
  timestamp: pino.stdTimeFunctions.isoTime,
  redact: ['req.headers.authorization', 'password', 'token', '*.card_number'], // ← §6
})

export function requestLogger(req, res, next) {
  const rid = req.headers['x-request-id'] || crypto.randomUUID()
  req.log = log.child({ request_id: rid })
  res.setHeader('x-request-id', rid)
  const start = Date.now()
  res.on('finish', () => {
    req.log.info({ method: req.method, path: req.route?.path || 'unknown',
      status: res.statusCode, latency_ms: Date.now() - start }, 'http_request')
  })
  next()
}
```

### Python — `structlog`

```python
import structlog, logging

structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,   # request_id từ contextvars
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.dict_tracebacks,       # stack có cấu trúc
        structlog.processors.JSONRenderer(),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
)
log = structlog.get_logger(service="payment-api", version="1.3.0", env="production")
# log.info("payment_completed", order_id=oid, amount=amount)
```

> Muốn nhanh/zero-alloc (Go): dùng `zerolog`/`zap` — API khác, field + JSON output giữ nguyên.

---

## 5. Request correlation — gom log của cùng một request

Gắn `request_id` vào context/MDC ở middleware (§4) → mọi log con tự mang theo, không truyền tay
qua từng hàm. Phát header `X-Request-ID` ra response để client/log đối chiếu.

Nếu gọi sang service khác: chuyển tiếp header `X-Request-ID` sang request đi, service nhận đọc lại
và gắn vào logger của nó → một `request_id` xuyên suốt.

> Cần correlation xuyên nhiều service + trace span (OTel/Jaeger) → dùng bản
> [`logging-observability.md`](logging-observability.md).

---

## 6. Security & Privacy — KHÔNG log những thứ này

**Cấm log thô:** password, token/JWT/API key, `Authorization` header, cookie session, số thẻ/CVV,
số tài khoản, PII đầy đủ (email/SĐT/địa chỉ/CCCD), raw body của endpoint auth/payment.

**Cách xử lý — redact tại nguồn, không dựa vào "nhớ không log":**
```
email → mask: "a***@gmail.com"
token → chỉ 4 ký tự cuối "…a1b2" hoặc bỏ hẳn
user  → log user_id (opaque), KHÔNG log tên/email
card  → chỉ 4 số cuối "**** 4242"
```
- pino: dùng option `redact`. structlog/zap: thêm processor/hook redact.
- Retention: xoá log theo hạn (GDPR); không lưu số thẻ đầy đủ (PCI).

---

## 7. Error logging — log một lần, đủ ngữ cảnh

- Log lỗi **MỘT lần ở boundary trên cùng** (handler/middleware), không log lại ở mỗi tầng khi bubble
  up → tránh 1 lỗi thành nhiều dòng.
- Kèm đủ: `error.type`, `message`, `error.stack`, chuỗi nguyên nhân, và `request_id` + id nghiệp vụ.
- Input user sai (400) → không phải `error`, chỉ trả 4xx.

```go
// ❌ Sai — log ở mọi tầng
func repo() error { log.Error("db failed", err); return err }
func svc()  error { log.Error("svc failed", err); return err }  // trùng

// ✅ Đúng — wrap lỗi, log 1 lần ở handler
func repo() error { return fmt.Errorf("insert payment: %w", err) }
func handler(c *gin.Context) {
    if err := svc.Pay(...); err != nil {
        logger.From(ctx).Error("payment_failed",
            slog.String("order_id", oid), slog.Any("error", err))
        c.JSON(500, gin.H{"error": "INTERNAL"})
    }
}
```

---

## 8. Message guidelines

- Message ngắn, mô tả **event đã xảy ra**, dạng `snake_case` ổn định để filter: `payment_completed`,
  `http_request`, `db_connect_failed`.
- Cấm message generic: "Error occurred", "Done", "Success".
- Đủ ngữ cảnh để hiểu event mà không cần tra cứu thêm.

```
❌ log.Error("Something went wrong with user 12345 amount 500")
✅ log.Error("payment_failed", user_id=12345, amount=500, error.type="Timeout")
```

---

## 9. Cấu hình theo môi trường

| Env | Level | Output |
|---|---|---|
| Development | `debug` | console pretty (pino-pretty / tint) |
| Staging | `info` | JSON |
| Production | `info` (`warn` nếu ồn) | JSON → stdout |

```
LOG_LEVEL=info
LOG_FORMAT=json     # dev có thể =pretty
APP_VERSION=1.3.0
APP_ENV=production
```

---

## 10. Pre-ship checklist

- [ ] Log ra stdout dạng JSON, 1 dòng/event (không printf, không ghi file trong app)
- [ ] Mọi dòng có: timestamp, level, message, service, version, env
- [ ] Middleware gắn `request_id`, phát header `X-Request-ID`, mọi log con mang theo
- [ ] Access log có method/path(pattern)/status/latency_ms
- [ ] Redact bật: không có password/token/PII/card trong log (test endpoint auth + payment)
- [ ] Level đúng: input user sai không phải `error`; lỗi log **một lần** ở boundary
- [ ] Prod = info (không bật debug toàn cục)
- [ ] Message dạng snake_case ổn định, dữ liệu biến thiên là field

---

## 11. Anti-patterns

- `fmt.Println` / `console.log` / `print` rải rác thay vì logger có cấu trúc → không filter được.
- App tự ghi log ra file rồi tự rotate → để Docker/hệ điều hành lo, app chỉ stdout.
- Log cùng một lỗi ở repo + service + handler → 1 lỗi thành nhiều dòng.
- Log password/token/PII "để debug" → rò rỉ; redact tại nguồn.
- Bật `debug` toàn cục ở prod → ngập log + lộ dữ liệu.
- Message generic "error"/"done" + nhồi biến vào chuỗi → không filter, không hiểu.
- Không có `request_id` → không gom được các dòng của cùng một request.
- Level sai: input user sai (400) log thành `error` → nhiễu, che lỗi thật.
- Nhét cả response body lớn vào mỗi dòng log → chậm, phình storage.

---

## 12. Khi nào chạy /logging

- Service nhỏ/mới, cần chuẩn logging từ đầu mà chưa cần observability stack.
- Log hiện tại là `printf` lộn xộn, không filter được.
- Sau sự cố "không tìm được log của request nào" → thiếu request_id.
- Khi hệ lớn lên (thêm tracing, Loki/ELK, queue) → chuyển sang [`logging-observability.md`](logging-observability.md).
