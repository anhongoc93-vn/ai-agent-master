# SePay Integration Playbook — VietQR + Deeplink

> Reusable guide. Copy và điền vào phần `[PLACEHOLDER]`.
> Áp dụng cho: Go backend (Gin) + React frontend.

---

## Tổng quan

SePay cung cấp 2 dịch vụ tách biệt:

| Dịch vụ | Dùng để | API Key |
|---------|---------|---------|
| **Bank Account API** | Nhận webhook khi có chuyển khoản vào tài khoản ngân hàng | `SEPAY_API_KEY` |
| **Payment Gateway (PG)** | Tạo checkout link cho card/ví điện tử | `SEPAY_PG_API_KEY` |

Playbook này cover **Bank Account API** (VietQR + webhook) — đây là luồng phổ biến nhất cho donation/payment nhỏ ở Việt Nam.

---

## Phần 1 — SePay Portal Setup (làm 1 lần)

### 1.1 Tạo tài khoản & link ngân hàng

1. Đăng ký tại `app.sepay.vn`
2. Vào **Tài khoản ngân hàng** → **Thêm tài khoản**
3. Điền thông tin ngân hàng (số TK, ngân hàng, chủ TK)
4. Xác minh OTP từ ngân hàng

### 1.2 Lấy API Key

1. Vào **Cài đặt** → **API** → **Tạo API Key**
2. Copy key → lưu ngay (chỉ hiện 1 lần)
3. Lưu vào `.env`:
   ```
   SEPAY_API_KEY=SEP-xxxxxxxxxxxx
   ```

### 1.3 Cấu hình Webhook

1. Vào **Webhook** → **Thêm webhook**
2. URL: `https://[YOUR_DOMAIN]/api/webhooks/sepay`
3. Copy **Webhook Secret** → lưu vào `.env`:
   ```
   SEPAY_WEBHOOK_SECRET=whsec_xxxxxxxxxxxx
   ```
4. Test: SePay gửi 1 request test → check logs

### 1.4 Lấy thông tin tài khoản ngân hàng

Vào **Tài khoản ngân hàng** → note lại:
```
SEPAY_BANK_CODE=VPB         # Mã ngân hàng viết tắt (VPB, VCB, TCB, MB...)
SEPAY_ACCOUNT_NO=0933899252  # Số tài khoản
SEPAY_ACCOUNT_NAME=NGUYEN VAN A  # Tên chủ tài khoản (in hoa, không dấu)
```

---

## Phần 2 — Environment Variables

Thêm vào `.env` (dev và prod riêng biệt):

```bash
# SePay — Bank Account (VietQR webhook)
SEPAY_API_KEY=SEP-xxxxxxxxxxxx
SEPAY_WEBHOOK_SECRET=whsec_xxxxxxxxxxxx
SEPAY_BANK_CODE=VPB
SEPAY_ACCOUNT_NO=[SỐ_TÀI_KHOẢN]
SEPAY_ACCOUNT_NAME=[TÊN_CHỦ_TK_IN_HOA]
```

---

## Phần 3 — Backend (Go / Gin)

### 3.1 Config struct

**File:** `configs/config.go`

```go
type SePayConfig struct {
    APIKey        string `mapstructure:"api_key"`
    WebhookSecret string `mapstructure:"webhook_secret"`
    BankCode      string `mapstructure:"bank_code"`
    AccountNo     string `mapstructure:"account_no"`
    AccountName   string `mapstructure:"account_name"`
}

type Config struct {
    // ... other config
    SePay SePayConfig `mapstructure:"sepay"`
}
```

**File:** `configs/yaml/config.dev.yaml`

```yaml
sepay:
  api_key: "${SEPAY_API_KEY}"
  webhook_secret: "${SEPAY_WEBHOOK_SECRET}"
  bank_code: "${SEPAY_BANK_CODE}"
  account_no: "${SEPAY_ACCOUNT_NO}"
  account_name: "${SEPAY_ACCOUNT_NAME}"
```

### 3.2 DB Migration

```sql
-- migrations/NNN_payments.sql
CREATE TABLE payments (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id       UUID NOT NULL REFERENCES users(id),
    amount        INTEGER NOT NULL,           -- VNĐ
    payment_method VARCHAR(20) NOT NULL DEFAULT 'vietqr',
    status        VARCHAR(20) NOT NULL DEFAULT 'pending',
    reference_code VARCHAR(20) UNIQUE NOT NULL,  -- "DH" + 8 digits
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at  TIMESTAMPTZ
);

CREATE INDEX idx_payments_user_id ON payments(user_id);
CREATE INDEX idx_payments_reference_code ON payments(reference_code);
CREATE INDEX idx_payments_status ON payments(status);
```

### 3.3 Service

**File:** `internal/service/paymentService.go`

```go
package service

import (
    "crypto/hmac"
    "crypto/rand"
    "crypto/sha256"
    "encoding/hex"
    "errors"
    "fmt"
    "strings"

    "your-app/global"
    "your-app/internal/repo"
)

var ErrPaymentNotFound = errors.New("PAYMENT_NOT_FOUND")

type PaymentResult struct {
    PaymentID     string `json:"payment_id"`
    ReferenceCode string `json:"reference_code"`
    Amount        int    `json:"amount"`
    BankCode      string `json:"bank_code,omitempty"`
    AccountNo     string `json:"account_no,omitempty"`
    AccountName   string `json:"account_name,omitempty"`
    QRImageURL    string `json:"qr_image_url,omitempty"`
    TransferLink  string `json:"transfer_link,omitempty"`
}

func CreatePayment(userID string, amount int) (*PaymentResult, error) {
    refCode := generateRefCode()
    p, err := repo.CreatePayment(userID, amount, refCode)
    if err != nil {
        return nil, err
    }

    cfg := global.Cfg.SePay
    return &PaymentResult{
        PaymentID:     p.ID,
        ReferenceCode: refCode,
        Amount:        amount,
        BankCode:      cfg.BankCode,
        AccountNo:     cfg.AccountNo,
        AccountName:   cfg.AccountName,
        QRImageURL:    buildVietQRURL(cfg.BankCode, cfg.AccountNo, amount, refCode, cfg.AccountName),
        TransferLink:  buildTransferLink(cfg.BankCode, cfg.AccountNo, amount, refCode),
    }, nil
}

// HandleSePayWebhook verifies HMAC và xử lý webhook từ SePay.
// SePay signs: sha256("{timestamp}.{body}") với full secret (kể cả "whsec_" prefix).
func HandleSePayWebhook(rawBody []byte, signature, timestamp string) error {
    if !verifyHMAC(rawBody, signature, timestamp) {
        return errors.New("INVALID_SIGNATURE")
    }

    refCode := extractRefCode(string(rawBody))
    if refCode == "" {
        return errors.New("REF_CODE_NOT_FOUND")
    }

    p, err := repo.GetPaymentByRefCode(refCode)
    if err != nil || p == nil {
        return ErrPaymentNotFound
    }
    if p.Status != "pending" {
        return nil // idempotent
    }

    if err := repo.CompletePayment(p.ID); err != nil {
        return err
    }

    // TODO: trigger post-payment business logic (reward tokens, send email, etc.)
    return nil
}

func verifyHMAC(body []byte, signature, timestamp string) bool {
    secret := global.Cfg.SePay.WebhookSecret
    if secret == "" {
        return false
    }
    signed := timestamp + "." + string(body)
    mac := hmac.New(sha256.New, []byte(secret))
    mac.Write([]byte(signed))
    expected := "sha256=" + hex.EncodeToString(mac.Sum(nil))
    return hmac.Equal([]byte(signature), []byte(expected))
}

func extractRefCode(body string) string {
    // SePay gửi ref code trong field "code" hoặc "content"
    for _, prefix := range []string{`"code":"`, `"content":"`} {
        idx := strings.Index(body, prefix)
        if idx == -1 {
            continue
        }
        idx += len(prefix)
        end := strings.Index(body[idx:], `"`)
        if end == -1 {
            continue
        }
        val := body[idx : idx+end]
        for _, part := range strings.Fields(val) {
            if strings.HasPrefix(part, "DH") && len(part) >= 4 {
                return part
            }
        }
        if strings.HasPrefix(val, "DH") && len(val) >= 4 {
            return val
        }
    }
    return ""
}

func generateRefCode() string {
    b := make([]byte, 8)
    rand.Read(b)
    const charset = "0123456789"
    for i := range b {
        b[i] = charset[int(b[i])%len(charset)]
    }
    return "DH" + string(b)
}

func buildVietQRURL(bankCode, accountNo string, amount int, addInfo, accountName string) string {
    if bankCode == "" || accountNo == "" {
        return ""
    }
    return fmt.Sprintf(
        "https://img.vietqr.io/image/%s-%s-compact2.png?amount=%d&addInfo=%s&accountName=%s",
        bankCode, accountNo, amount, addInfo,
        strings.ReplaceAll(accountName, " ", "%20"),
    )
}

// buildTransferLink tạo VietQR deeplink — chỉ hoạt động trên Android/iOS.
func buildTransferLink(bankCode, accountNo string, amount int, refCode string) string {
    if bankCode == "" || accountNo == "" {
        return ""
    }
    return fmt.Sprintf(
        "https://dl.vietqr.io/pay?app=%s&ba=%s&am=%d&tn=%s",
        bankCode, accountNo, amount, refCode,
    )
}
```

### 3.4 Controller

**File:** `internal/controllers/paymentController.go`

```go
package controllers

import (
    "errors"
    "io"
    "net/http"

    "your-app/internal/service"
    "your-app/response"

    "github.com/gin-gonic/gin"
)

func CreatePayment(c *gin.Context) {
    userID := c.GetString("userID")
    var req struct {
        Amount int `json:"amount"`
    }
    if err := c.ShouldBindJSON(&req); err != nil || req.Amount < 1000 || req.Amount > 500000 {
        c.JSON(http.StatusBadRequest, gin.H{"error": "INVALID_AMOUNT"})
        return
    }
    result, err := service.CreatePayment(userID, req.Amount)
    if err != nil {
        c.JSON(http.StatusInternalServerError, gin.H{"error": "SERVER_ERROR"})
        return
    }
    c.JSON(http.StatusCreated, gin.H{"data": result})
}

func GetPaymentStatus(c *gin.Context) {
    userID := c.GetString("userID")
    paymentID := c.Param("id")
    status, err := service.GetPaymentStatus(paymentID, userID)
    if err != nil {
        c.JSON(http.StatusNotFound, gin.H{"error": "PAYMENT_NOT_FOUND"})
        return
    }
    c.JSON(http.StatusOK, gin.H{"data": gin.H{"status": status}})
}

func SePayWebhook(c *gin.Context) {
    rawBody, err := io.ReadAll(c.Request.Body)
    if err != nil {
        c.JSON(http.StatusBadRequest, gin.H{"error": "INVALID_BODY"})
        return
    }
    signature := c.GetHeader("X-Sepay-Signature")
    timestamp := c.GetHeader("X-Sepay-Timestamp")

    if err := service.HandleSePayWebhook(rawBody, signature, timestamp); err != nil {
        if err.Error() == "INVALID_SIGNATURE" {
            c.JSON(http.StatusUnauthorized, gin.H{"error": "INVALID_SIGNATURE"})
            return
        }
        // Các lỗi khác vẫn trả 200 để SePay không retry vô tận
    }
    // SePay yêu cầu {"success": true} để confirm nhận webhook
    c.JSON(http.StatusOK, gin.H{"success": true})
}
```

### 3.5 Router

**File:** `internal/routers/router.go`

```go
// Public — webhook không cần auth
r.POST("/api/webhooks/sepay", controllers.SePayWebhook)

// Auth required
authApi.POST("/payments", controllers.CreatePayment)
authApi.GET("/payments/:id/status", controllers.GetPaymentStatus)
```

---

## Phần 4 — Frontend (React)

### 4.1 API helper

**File:** `src/api/payment.js`

```js
import api from './axios'
import axios from 'axios'

export const createPayment = (amount) =>
  api.post('/payments', { amount })

export const getPaymentStatus = (id) =>
  api.get(`/payments/${id}/status`)
```

### 4.2 PaymentModal component

**Pattern cơ bản:**

```jsx
import { useState, useEffect, useRef } from 'react'
import { createPayment, getPaymentStatus } from '../api/payment'

// VietQR deeplink chỉ hoạt động trên Android/iOS
const isMobile = /Android|iPhone|iPad|iPod/i.test(navigator.userAgent)

const POLL_INTERVAL = 3000   // 3s
const TIMEOUT_MS = 15 * 60 * 1000  // 15 phút

export default function PaymentModal({ amount, onClose, onSuccess }) {
  const [step, setStep] = useState('qr') // qr | success | timeout
  const [payment, setPayment] = useState(null)
  const [timeLeft, setTimeLeft] = useState(TIMEOUT_MS)
  const pollRef = useRef(null)
  const timerRef = useRef(null)

  useEffect(() => {
    createPayment(amount).then(res => {
      const data = res.data.data
      setPayment(data)
      startPolling(data.payment_id)
    })
    return () => {
      clearInterval(pollRef.current)
      clearInterval(timerRef.current)
    }
  }, [])

  function startPolling(paymentId) {
    const start = Date.now()
    timerRef.current = setInterval(() => {
      const remaining = TIMEOUT_MS - (Date.now() - start)
      if (remaining <= 0) { setStep('timeout'); clearAll(); return }
      setTimeLeft(remaining)
    }, 1000)

    pollRef.current = setInterval(async () => {
      const res = await getPaymentStatus(paymentId).catch(() => null)
      if (!res) return
      const { status } = res.data.data
      if (status === 'completed') { clearAll(); setStep('success'); onSuccess?.() }
      if (status === 'expired' || status === 'failed') { clearAll(); setStep('timeout') }
    }, POLL_INTERVAL)
  }

  function clearAll() {
    clearInterval(pollRef.current)
    clearInterval(timerRef.current)
  }

  return (
    <div className="modal">
      {step === 'qr' && payment && (
        <>
          {/* Deeplink button — mobile only */}
          {payment.transfer_link && isMobile && (
            <a href={payment.transfer_link} target="_blank" rel="noopener noreferrer"
               className="btn-primary">
              📲 Mở app ngân hàng
            </a>
          )}

          {/* QR code — luôn hiện (fallback cho desktop + những ngân hàng không support deeplink) */}
          {payment.qr_image_url && (
            <img src={payment.qr_image_url} alt="VietQR" />
          )}

          {/* Transfer info */}
          <div>Ngân hàng: {payment.bank_code}</div>
          <div>Số TK: {payment.account_no}</div>
          <div>Số tiền: {payment.amount.toLocaleString('vi-VN')}đ</div>
          <div>Nội dung CK: {payment.reference_code}</div>

          <div>Hết hạn sau: {Math.floor(timeLeft / 60000)}:{String(Math.floor((timeLeft % 60000) / 1000)).padStart(2, '0')}</div>
          <div>Đang chờ thanh toán...</div>
        </>
      )}

      {step === 'success' && (
        <div>
          <div>🎉 Thanh toán thành công!</div>
          <button onClick={onClose}>Đóng</button>
        </div>
      )}

      {step === 'timeout' && (
        <div>
          <div>⏰ Hết thời gian</div>
          <button onClick={onClose}>Thử lại</button>
        </div>
      )}
    </div>
  )
}
```

---

## Phần 5 — Luồng hoạt động

```
User chọn amount → POST /payments → backend tạo record (status=pending)
    → frontend nhận QRImageURL + TransferLink
    → hiện QR / nút mở app ngân hàng
    → frontend poll GET /payments/:id/status mỗi 3s

User chuyển tiền → ngân hàng báo SePay → SePay gọi webhook POST /api/webhooks/sepay
    → backend verify HMAC
    → extract reference_code từ body
    → UPDATE payments SET status='completed'
    → trigger business logic (reward, email, etc.)

Frontend poll thấy status='completed' → hiện success screen
```

---

## Phần 6 — Gotchas & Lessons Learned

### HMAC Signature

SePay ký theo format: `sha256("{timestamp}.{body}")` dùng **full secret key kể cả prefix `whsec_`**.

```go
// ✅ Đúng
signed := timestamp + "." + string(body)
mac := hmac.New(sha256.New, []byte("whsec_xxxx"))  // full key

// ❌ Sai — strip prefix
mac := hmac.New(sha256.New, []byte("xxxx"))
```

### Reference Code trong webhook body

SePay đặt mã tham chiếu trong field `"code"` **hoặc** `"content"` tuỳ ngân hàng. Luôn check cả 2 field.

### Webhook idempotency

SePay có thể gửi webhook trùng lặp. Luôn check `status != 'pending'` trước khi process:

```go
if p.Status != "pending" {
    return nil // đã xử lý rồi, bỏ qua
}
```

### VietQR deeplink — mobile only

`https://dl.vietqr.io/pay?...` trả lỗi `{"message":"Deeplink not suppport on your os: mac os"}` trên desktop. **Ẩn nút trên non-mobile:**

```js
const isMobile = /Android|iPhone|iPad|iPod/i.test(navigator.userAgent)
{payment.transfer_link && isMobile && <a href={payment.transfer_link}>Mở app ngân hàng</a>}
```

### Env vars trên prod

Đây là lỗi hay gặp nhất: deploy xong QR không hiện vì SEPAY env vars chưa có trên prod `.env`. Luôn verify sau deploy:

```bash
docker exec <api-container> env | grep SEPAY
# Phải thấy đủ 5 vars: API_KEY, WEBHOOK_SECRET, BANK_CODE, ACCOUNT_NO, ACCOUNT_NAME
```

### Timeout 15 phút

Đặt TTL cho payment record. User mở QR rồi bỏ → record thành `expired` thay vì `pending` mãi mãi. Implement bằng cronjob hoặc check trong polling:

```go
// Trong GET /payments/:id/status:
if time.Since(p.CreatedAt) > 15*time.Minute && p.Status == "pending" {
    repo.ExpirePayment(p.ID)
    return "expired", nil
}
```

---

## Phần 7 — Test Checklist

- [ ] `SEPAY_WEBHOOK_SECRET` đúng (copy từ portal, không bị truncate)
- [ ] Webhook URL accessible từ internet (không phải localhost)
- [ ] Test webhook: SePay portal → **Test webhook** → log phải thấy `200 OK`
- [ ] Chuyển thật 2,000đ → kiểm tra DB `payments` table có `status=completed`
- [ ] Poll frontend nhận `completed` → success screen hiện
- [ ] Mobile: tap deeplink → mở app ngân hàng đúng
- [ ] Desktop: nút deeplink ẩn → chỉ thấy QR

---

## Phần 8 — Bank Code Reference

Các ngân hàng phổ biến:

| Ngân hàng | `SEPAY_BANK_CODE` |
|-----------|-------------------|
| VPBank | `VPB` |
| Vietcombank | `VCB` |
| Techcombank | `TCB` |
| MB Bank | `MB` |
| ACB | `ACB` |
| BIDV | `BIDV` |
| Vietinbank | `CTG` |
| Agribank | `AGR` |
| TPBank | `TPB` |
| Sacombank | `STB` |

Full list: `https://api.vietqr.io/v2/banks`

---

## Phần 9 — Activity Log Pattern (Generic Audit Trail)

> Pattern này độc lập với SePay — dùng được cho bất kỳ payment provider nào.
> Đây là "append-only event log" — không bao giờ update, chỉ thêm row mới.

### Schema

```sql
CREATE TABLE payment_activity_log (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  payment_id  UUID NOT NULL REFERENCES payments(id) ON DELETE CASCADE,
  actor       TEXT NOT NULL,   -- "System" hoặc admin email
  action      TEXT NOT NULL,   -- xem Action Registry bên dưới
  meta        JSONB DEFAULT '{}',
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_payment_activity_log_payment_id ON payment_activity_log(payment_id);
```

### Action Registry

| `action` | `actor` | `meta` tiêu biểu |
|----------|---------|------------------|
| `webhook_received` | `"System"` | `{gateway, amount, ref_code, attempt, raw_headers, raw_body}` |
| `webhook_failed` | `"System"` | `{reason, attempt}` |
| `status_changed` | `"System"` hoặc admin | `{from, to}` |
| `reward_credited` | `"System"` | `{type, amount}` (tokens/credits) |
| `mark_completed` | admin email | `{note}` |

### Repo

```go
func LogPaymentActivity(paymentID, actor, action string, meta map[string]any) error {
    b, _ := json.Marshal(meta)
    _, err := global.DB.Exec(`
        INSERT INTO payment_activity_log (payment_id, actor, action, meta)
        VALUES ($1, $2, $3, $4)
    `, paymentID, actor, action, string(b))
    return err
}

func GetWebhookAttemptCount(paymentID string) int {
    var count int
    global.DB.QueryRow(`
        SELECT COUNT(*) FROM payment_activity_log
        WHERE payment_id = $1 AND action = 'webhook_received'
    `, paymentID).Scan(&count)
    return count
}

func GetPaymentActivity(paymentID string) ([]PaymentActivity, error) {
    var rows []PaymentActivity
    err := global.DB.Select(&rows, `
        SELECT * FROM payment_activity_log
        WHERE payment_id = $1 ORDER BY created_at ASC
    `, paymentID)
    return rows, err
}
```

### Webhook handler — log từng attempt riêng biệt

```go
func HandleWebhook(rawBody []byte, rawHeaders map[string]string) (bool, error) {
    // ... verify, find payment ...

    attempt := GetWebhookAttemptCount(payment.ID) + 1

    // Log TRƯỚC khi process (kể cả nếu sau đó bị lỗi)
    go LogPaymentActivity(payment.ID, "System", "webhook_received", map[string]any{
        "gateway":     "SePay",
        "amount":      amount,
        "ref_code":    refCode,
        "attempt":     attempt,
        "raw_headers": rawHeaders,
        "raw_body":    string(rawBody),
    })

    if err := CompletePayment(payment.ID); err != nil {
        go LogPaymentActivity(payment.ID, "System", "webhook_failed", map[string]any{
            "reason": err.Error(), "attempt": attempt,
        })
        return false, err
    }

    go LogPaymentActivity(payment.ID, "System", "status_changed", map[string]any{"from": "pending", "to": "completed"})
    // ... credit reward, log reward_credited ...
    return true, nil
}
```

> **Rule:** Mỗi webhook retry = 2 rows mới (`webhook_received` + `webhook_failed`). Không aggregate. Raw body được lưu trong `webhook_received.meta.raw_body` — dùng cho "Raw Webhook" tab trong admin.

---

## Phần 10 — Admin Panel Patterns

### Routes cần thêm

```go
admin.GET("/payments",              AdminListPayments)
admin.GET("/payments/:id/activity", AdminGetPaymentActivity)
admin.POST("/payments/:id/complete", AdminCompletePayment)
```

### AdminListPayments — query pattern

```go
type PaymentAdminFilter struct {
    Status string // "" | "completed" | "pending" | "failed" | "expired"
    Search string // email hoặc reference_code
    From   string // YYYY-MM-DD
    To     string // YYYY-MM-DD
    Limit  int
    Offset int
}

// Query: JOIN payments + users, dynamic WHERE, COALESCE defaults
SELECT p.*, u.email AS user_email, u.first_name || ' ' || u.last_name AS user_name
FROM payments p
JOIN users u ON u.id = p.user_id
WHERE 1=1
  [AND p.status = $n]
  [AND (u.email ILIKE $n OR p.reference_code ILIKE $n)]
  [AND p.created_at >= $n]
  [AND p.created_at <= $n]
ORDER BY p.created_at DESC
LIMIT $n OFFSET $n
```

### AdminCompletePayment — resolve actor email

```go
func AdminCompletePayment(c *gin.Context) {
    adminID := c.GetString("userID")
    paymentID := c.Param("id")

    // Resolve admin email để làm actor trong activity log
    admin, _ := repo.GetUserByID(adminID)
    actor := admin.Email

    service.CompletePaymentByAdmin(paymentID, actor)
    c.JSON(200, gin.H{"success": true})
}

// Service:
func CompletePaymentByAdmin(paymentID, actor string) error {
    p, _ := repo.GetPaymentByAdminID(paymentID)
    if p.Status == "completed" { return errors.New("ALREADY_COMPLETED") }

    repo.CompletePayment(paymentID)
    go LogPaymentActivity(paymentID, actor, "mark_completed", map[string]any{})
    go LogPaymentActivity(paymentID, actor, "status_changed", map[string]any{"from": "pending", "to": "completed"})
    // credit reward nếu cần
    return nil
}
```

### Frontend Admin — Transaction Detail Modal

```
DonationDetailModal
  ├── Header: reference_code + loại thanh toán
  ├── Info grid: status badge, reward, amount, time, user email
  ├── Tab "Activity Log"
  │     └── Timeline rows: [timestamp] [ActorBadge] [action monospace] [MetaSummary]
  │         MetaSummary: tóm tắt meta theo action type
  │         webhook_received → "SePay · 10,000đ · attempt #1"
  │         webhook_failed   → "lỗi message · attempt #1"
  │         status_changed   → "pending → completed"
  │         reward_credited  → "+100 credits"
  │         mark_completed   → "manual"
  ├── Tab "Raw Webhook"
  │     └── Lấy event webhook_received cuối cùng
  │         → hiện raw_headers + raw_body dạng <pre> dark terminal
  └── Footer (chỉ khi status='pending')
        └── "Mark done" → confirm dialog → POST /admin/payments/:id/complete
```

### total_paid trong User Manager

Thêm column "Paid" vào bảng users, hiện tổng amount các payments completed:

```sql
-- Thêm vào query ListUsers
LEFT JOIN (
    SELECT user_id, SUM(amount) AS total_paid
    FROM payments WHERE status = 'completed'
    GROUP BY user_id
) p ON p.user_id = u.id
-- Trong SELECT: COALESCE(p.total_paid, 0) AS total_paid
```

---

## Phần 11 — Checklist Clone sang App Mới

```bash
# 1. DB
cp migrations/NNN_payments.sql          → new-app/migrations/
cp migrations/NNN_payment_activity_log.sql → new-app/migrations/
# Thay tên table nếu cần (payments → orders, donations, subscriptions...)

# 2. Backend
cp internal/repo/donationRepo.go        → paymentRepo.go    (đổi tên struct/func)
cp internal/repo/donationActivityRepo.go → paymentActivityRepo.go
cp internal/service/donationService.go  → paymentService.go
cp internal/controllers/donationController.go → paymentController.go
# Sửa: package imports, table names, reward logic, reference_code prefix

# 3. Frontend
cp src/components/DonationModal.jsx     → PaymentModal.jsx
# Sửa: amount presets, success message, reward display

# 4. Admin
cp admin/src/pages/Donations.jsx        → Payments.jsx
# Sửa: column labels, route path, API endpoint paths

# 5. Env vars — thêm vào .env.example
SEPAY_BANK_CODE=
SEPAY_ACCOUNT_NO=
SEPAY_ACCOUNT_NAME=
```

### Những gì PHẢI đổi

| Item | Đổi sang |
|------|----------|
| `reference_code` prefix | prefix của app mới (vd: `"MYAPP-"`) |
| Table name | `payments` / `orders` / `donations` tuỳ domain |
| Reward logic | reward function của app mới |
| Min amount for reward | tuỳ business rule |
| Admin route prefix | `/admin/payments` hoặc tên phù hợp |
| Sidebar label | `"Payments"` / `"Orders"` tuỳ app |

### Những gì KHÔNG cần đổi

- Activity log schema (generic — action TEXT + meta JSONB không phụ thuộc domain)
- VietQR URL format + deeplink format
- Polling pattern (3s interval, 15min timeout)
- Transaction Detail Modal structure (2 tabs: Activity Log + Raw Webhook)
- `mark_completed` flow (admin manual override)
