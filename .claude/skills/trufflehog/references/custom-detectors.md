# TruffleHog — Custom detector (key nội bộ, mật khẩu generic)

> TruffleHog chỉ bắt key **có định dạng của hãng** (`ghp_…`, `sk_live_…`, `AKIA…`) để ít nhiễu. Muốn
> bắt key API nội bộ của công ty, hoặc `DB_PASSWORD=…` gõ cứng trong config → viết custom detector
> (YAML) và nạp bằng `--config`. Tính năng còn **alpha** — cú pháp có thể đổi giữa các bản.
> Mọi ví dụ dưới đã chạy thử trên v3.99.2.

## Mục lục

1. [Khi nào cần](#1-khi-nào-cần)
2. [Cấu trúc file YAML](#2-cấu-trúc-file-yaml)
3. [Ví dụ A — key API nội bộ có tiền tố riêng](#3-ví-dụ-a--key-api-nội-bộ-có-tiền-tố-riêng)
4. [Ví dụ B — mật khẩu/secret gõ cứng trong `.env`, YAML, JSON](#4-ví-dụ-b--mật-khẩusecret-gõ-cứng)
5. [Verify bằng webhook (server Node)](#5-verify-bằng-webhook-server-node)
6. [Bộ lọc giảm nhiễu](#6-bộ-lọc-giảm-nhiễu)
7. [Vòng lặp test detector](#7-vòng-lặp-test-detector)
8. [Bẫy](#8-bẫy)

---

## 1. Khi nào cần

| Muốn bắt | Custom detector? |
|---|---|
| Key nội bộ: `acme_live_…`, `internal-svc-…` | ✅ Ví dụ A — kèm webhook verify càng tốt |
| `password=`, `secret:`, `"clientSecret": "…"` gõ cứng trong config | ✅ Ví dụ B — chấp nhận nhiễu hơn, **không** verify được |
| Key của hãng phổ biến (Stripe, GitHub, OpenAI…) | ❌ Đã có sẵn 800+ detector — kiểm tra `DetectorName` trước |
| SaaS ít người dùng chưa có detector | ✅ Tạm dùng custom; về lâu dài có thể đóng góp detector cho upstream |

---

## 2. Cấu trúc file YAML

```yaml
detectors:
  - name: AcmeKey                 # tên riêng — xuất hiện ở ExtraData.name trong output
    keywords: [acme_live_]        # BẮT BUỘC ≥1. Lọc nhanh: chunk không chứa keyword → bỏ qua regex
    regex:                        # BẮT BUỘC ≥1. Nhiều regex → TẤT CẢ phải khớp trong cùng chunk
      key: '\b(acme_live_[A-Za-z0-9]{24})\b'   # có group () → secret = group 1; không có → cả match
    # --- tuỳ chọn ---
    primary_regex_name: key       # regex dùng để tính số dòng khi có nhiều regex
    entropy: 3.0                  # bỏ secret có độ ngẫu nhiên thấp
    exclude_words: [example]      # secret CHỨA chuỗi này → bỏ (so khớp chuỗi con)
    exclude_regexes_capture: []   # regex áp lên phần secret (group) → khớp thì bỏ
    exclude_regexes_match: []     # regex áp lên CẢ đoạn match → khớp thì bỏ
    validations:                  # bù cho RE2 không có lookahead
      key:
        contains_digit: true
        contains_uppercase: true
        # contains_lowercase / contains_special_char
    verify:                       # bỏ cả mục này → mọi kết quả là unverified (vẫn hữu ích)
      - endpoint: https://verify.internal.example.com/trufflehog
        unsafe: false             # endpoint http:// → BẮT BUỘC unsafe: true
        headers: ["Authorization: Bearer <VERIFIER_TOKEN>"]   # YAML KHÔNG tự thay biến môi trường
        successRanges: ["200"]    # mã → key SỐNG (verified)
        rotatedRanges: ["401", "403"]   # mã → key ĐÃ CHẾT (unverified)
```

Quy tắc mã HTTP trả về từ webhook:

| Cấu hình | Kết quả |
|---|---|
| Không đặt cả hai range | Chỉ `200` = verified, còn lại = unverified |
| Chỉ `successRanges` | Khớp = verified; không khớp = unverified |
| Chỉ `rotatedRanges` | Khớp = unverified; không khớp = verified |
| Cả hai, không khớp cái nào | unknown |
| Không gọi được endpoint (mạng, TLS, auth) | unknown (có `VerificationError`) |

Range viết `"200-204"` được. Nhiều mục `verify` → thử lần lượt tới khi có câu trả lời dứt khoát.

Webhook đặt sau proxy OAuth2 → thêm `auth.oauth2` (chỉ hỗ trợ grant ROPC: `tokenEndpoint`,
`ropc.username/password/clientId/clientSecret/scope`, tuỳ chọn `tokenHeader`). Token tự lấy lại khi hết hạn.

---

## 3. Ví dụ A — key API nội bộ có tiền tố riêng

`trufflehog.acme.yml`:

```yaml
detectors:
  - name: AcmeKey
    keywords: [acme_live_]
    regex:
      key: '\b(acme_live_[A-Za-z0-9]{24})\b'
    verify:
      - endpoint: http://127.0.0.1:8787/
        unsafe: true
        headers: ["Authorization: Bearer dev-only"]
        successRanges: ["200"]
        rotatedRanges: ["403"]
```

```bash
trufflehog filesystem . --config=trufflehog.acme.yml --results=verified,unknown
trufflehog git file://. --config=trufflehog.acme.yml          # dùng được với MỌI subcommand
```

Key gồm 2 phần (vd. `client_id` + `client_secret`): khai báo 2 regex — TruffleHog ghép **mọi tổ hợp**
match (tối đa 100/chunk) và gửi từng cặp lên webhook.

---

## 4. Ví dụ B — mật khẩu/secret gõ cứng

Bản mẫu chính thức `examples/generic_config_secrets.yml` bỏ sót `SMTP_PASS=` và tính sai số dòng khi
regex nuốt ký tự xuống dòng. Bản dưới đã sửa và test với `.env`, YAML, JSON:

```yaml
# trufflehog.generic.yml
detectors:
  - name: hardcoded-config-secret
    keywords: [secret, pass, pwd, key, token, credential, auth]
    regex:
      secret: '(?im)^[ \t]*(?:export[ \t]+)?["'']?[\w.-]*(?:secret|pass(?:w(?:or)?d)?|pwd|api[_-]?key|private[_-]?key|token|credentials?|auth)[\w.-]*["'']?[ \t]*[=:][ \t]*["''`]?([^\s"''`#,;]{8,200})'
    entropy: 3.0
    exclude_regexes_capture:
      - '^\$\{?[A-Za-z_][A-Za-z0-9_]*\}?$'        # ${VAR}, $VAR
      - '^\{\{.*\}\}$'                            # {{ secrets.X }}
      - '^(?:process\.env|import\.meta\.env)\.'   # process.env.X
    exclude_words: [changeme, example, placeholder, dummy, your_, xxxxxx, redacted, todo]
```

Kết quả test trên file mẫu:

| Dòng | Có bị báo? |
|---|---|
| `DB_PASSWORD=Xk9vQ2mPz7Lw` · `SMTP_PASS=hunter2Hunter2Qz` · `SESSION_TOKEN="aB3dE5gH7jK9mN1p"` | ✅ |
| `"clientSecret": "Zr8Lq2Vw6Tn4Pb9X",` · `password: 'Mv7Kp3Qz9Wd2'` · `export AWS_SECRET_KEY=…` | ✅ |
| `API_KEY=${API_KEY}` · `JWT_SECRET=changeme-in-prod` · `STRIPE_SECRET=process.env.STRIPE_SECRET` | ❌ (đúng ý) |
| `GITHUB_TOKEN={{ secrets.GH }}` · `PORT=3000` · `author: "Nguyen Van Anh"` | ❌ (đúng ý) |

- Generic detector **luôn nhiễu hơn** detector của hãng → chạy riêng cho audit; trong CI nên chỉ báo
  (không `--fail`) hoặc giới hạn đường dẫn bằng `-i`.
- `filesystem` quét cả `.env` local (chưa commit) → kết quả ở đó là bình thường. Dùng với `git` để
  biết mật khẩu nào **đã lọt vào lịch sử**.
- Lọc riêng kết quả của detector này: `--json | jq 'select(.ExtraData.name=="hardcoded-config-secret")'`.

---

## 5. Verify bằng webhook (server Node)

TruffleHog gửi `POST` với body JSON:

```json
{ "AcmeKey": { "key": ["acme_live_Q7mK2xRb9TzLw4Np8VcHs3Jd", "acme_live_Q7mK2xRb9TzLw4Np8VcHs3Jd"] } }
```

`{ <tên detector>: { <tên regex>: [ toàn bộ match, group 1, group 2, … ] } }`.

Server mẫu (Node 18+, không cần thư viện — đã chạy thử: 200 → verified, 403 → unverified, server tắt → unknown):

```js
// verifier.mjs — chạy: node verifier.mjs
import http from 'node:http';

const AUTH = `Bearer ${process.env.VERIFIER_TOKEN}`;     // khớp header trong YAML

async function isLive(key) {
  // Gọi API thật của bạn bằng key, vd: GET /v1/me với Authorization: Bearer <key>
  const res = await fetch('https://api.acme.internal/v1/me', { headers: { Authorization: `Bearer ${key}` } });
  return res.ok;
}

http.createServer((req, res) => {
  if (req.method !== 'POST' || req.headers.authorization !== AUTH) return res.writeHead(401).end();
  let body = '';
  req.on('data', (c) => (body += c));
  req.on('end', async () => {
    try {
      const [full, captured] = JSON.parse(body).AcmeKey.key;
      res.writeHead((await isLive(captured ?? full)) ? 200 : 403).end();
    } catch {
      res.writeHead(400).end();       // 400 không thuộc range nào → unknown (nếu cấu hình cả 2 range)
    }
  });
}).listen(8787, '127.0.0.1');
```

Lưu ý bảo mật:
- Webhook **nhận secret thật** → chỉ bind nội bộ/HTTPS, bắt buộc header xác thực, **không log body**.
- Header trong YAML là secret và TruffleHog **không** thay `${VAR}` trong config → đừng commit giá trị
  thật; commit file mẫu rồi sinh file thật lúc chạy CI: `envsubst < trufflehog.tpl.yml > /tmp/th.yml`.
- Endpoint `http://` phải `unsafe: true`, nên chỉ dùng cho `127.0.0.1`.

---

## 6. Bộ lọc giảm nhiễu

| Bộ lọc | Áp lên | Dùng khi |
|---|---|---|
| `entropy: 3.0` | Secret | Bỏ giá trị lặp/đơn giản (`aaaaaaaa`, `password1`); tăng dần nếu nhiễu |
| `exclude_words` | Secret (chuỗi con, không phân biệt ranh giới từ) | Placeholder: `changeme`, `example`, `your_` |
| `exclude_regexes_capture` | Phần secret (group) | Giá trị là tham chiếu: `${VAR}`, `{{ }}`, `process.env.X`, `vault://` |
| `exclude_regexes_match` | Cả đoạn match | Bỏ theo **tên khoá**: `(?i)public[_-]?key`, `token[_-]?url` |
| `validations` | Secret của regex được chỉ định | Bắt buộc có số/hoa/thường/ký tự đặc biệt (thay cho lookahead) |

Ngoài ra TruffleHog tự loại unverified chứa từ "giả" phổ biến (vd. `example`) ở mọi detector.

---

## 7. Vòng lặp test detector

```bash
# 1. Fixture có cả ca phải bắt và ca phải bỏ — dùng chuỗi trông NGẪU NHIÊN
cat > fixture.env <<'EOF'
DB_PASSWORD=Xk9vQ2mPz7Lw
API_KEY=${API_KEY}
EOF

# 2. Chạy offline, xem đủ cột
trufflehog filesystem fixture.env --config=trufflehog.generic.yml --no-verification --no-update --json 2>/dev/null \
  | jq -r '[(.SourceMetadata.Data.Filesystem.line|tostring), .ExtraData.name, .Raw] | @tsv'

# 3. Xem cái gì bị bộ lọc ăn mất (debug filter)
trufflehog filesystem fixture.env --config=trufflehog.generic.yml --no-verification --results=filtered_unverified --json
```

```
- [ ] Mọi ca "phải bắt" đều ra, đúng số dòng
- [ ] Mọi ca "phải bỏ" không ra
- [ ] Chạy thử trên repo thật → đọc 20 kết quả đầu, nhiễu > ~30% → siết regex / tăng entropy / thêm exclude
- [ ] Có verify → test đủ 3 nhánh: key sống (verified), key chết (unverified), tắt server (unknown)
```

---

## 8. Bẫy

| Bẫy | Hậu quả | Sửa |
|---|---|---|
| Regex mở đầu bằng thứ khớp được ký tự xuống dòng (vd. `\s`, `[\s"']`) | Match bắt đầu từ dòng trên → **số dòng lệch 1** (đã test) | Dùng `(?m)^[ \t]*` hoặc `\b` |
| Dùng lookahead `(?=…)`, backreference `\1` | RE2 không hỗ trợ → TruffleHog dừng: `invalid or unsupported Perl syntax` | `validations` / `exclude_regexes_*` |
| Chuỗi YAML nháy đơn chứa `'` | YAML hỏng | Nhân đôi: `''` (như ví dụ B) |
| Quên `keywords` hoặc keyword không xuất hiện trong text | Regex không bao giờ chạy | Keyword phải là chuỗi chắc chắn có mặt gần secret (so khớp không phân biệt hoa thường) |
| Fixture test dùng `…EXAMPLE…`, `xxxx` | Bị lọc false-positive → tưởng detector hỏng | Dùng chuỗi trông ngẫu nhiên |
| `endpoint: http://…` thiếu `unsafe: true` | Dừng ngay: `http endpoint must have unsafe=true` | Thêm `unsafe: true` (chỉ cho localhost) |
| `--exclude-detectors=CustomRegex` | Tắt **toàn bộ** custom detector cùng lúc | Muốn tắt 1 cái → xoá khỏi YAML |
| Đặt `sources:` cùng file và chạy subcommand khác `multi-scan` | Lỗi `ambiguous configuration` | Tách file: detector riêng, source riêng |
