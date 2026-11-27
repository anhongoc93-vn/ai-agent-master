# TruffleHog — Cờ toàn cục, kết quả, exit code, JSON

> Cờ toàn cục đặt được ở mọi subcommand: `trufflehog git file://. --json --results=verified`.
> Viết `--since_commit` hay `--since-commit` đều được (gạch dưới tự đổi thành gạch ngang).
> Bản v3.99.2 — cờ ẩn/đổi tên ở bản khác → `trufflehog --help-long`.

## Mục lục

1. [Kết quả: 4 giá trị `--results`](#1-kết-quả-4-giá-trị---results)
2. [Exit code + `--fail`](#2-exit-code----fail)
3. [Bảng cờ theo nhóm](#3-bảng-cờ-theo-nhóm)
4. [Chọn detector: `--include-detectors` / `--exclude-detectors`](#4-chọn-detector)
5. [File include/exclude đường dẫn (`-i` / `-x`)](#5-file-includeexclude-đường-dẫn--i---x)
6. [Định dạng output](#6-định-dạng-output)
7. [JSON schema — đọc từng trường](#7-json-schema--đọc-từng-trường)
8. [Công thức `jq` (đã chạy thử)](#8-công-thức-jq-đã-chạy-thử)

---

## 1. Kết quả: 4 giá trị `--results`

| Giá trị | Nghĩa | Mặc định có? |
|---|---|---|
| `verified` | API xác nhận key **còn sống** | ✅ |
| `unknown` | Thử verify nhưng lỗi (mạng, timeout, API sập) — có trường `VerificationError` | ✅ |
| `unverified` | Detector khớp nhưng verify báo không hợp lệ, hoặc đang `--no-verification` | ✅ |
| `filtered_unverified` | Unverified **lẽ ra bị lọc** (bởi `--filter-unverified`, `--filter-entropy`…) — để debug bộ lọc | ❌ |

```bash
--results=verified                    # chỉ thứ chắc chắn sống — ít nhiễu nhất
--results=verified,unknown            # khuyên dùng cho CI + hook
--results=verified,unverified,unknown # = mặc định, dùng khi audit đầy đủ
```

`--only-verified` là cờ cũ (đã ẩn) = `--results=verified`.

---

## 2. Exit code + `--fail`

| Code | Khi nào |
|---|---|
| `0` | Không lỗi, không có kết quả (hoặc có kết quả nhưng **không** dùng `--fail`) |
| `183` | Có ít nhất 1 kết quả **sau khi lọc theo `--results`** và đang dùng `--fail` |
| `1` | Lỗi (nguồn không quét xong, config sai, regex trong `-x` hỏng…) |

- `--fail` chỉ đếm kết quả **đã qua** `--results` → `--results=verified --fail` không chặn vì unverified.
- `--fail-on-scan-errors`: lỗi nhỏ giữa chừng (file không đọc được…) cũng trả code khác 0. Bật trong CI
  khi bạn cần "quét không trọn = fail".
- Trong shell script: `trufflehog … --fail; rc=$?; [ $rc -eq 183 ] && echo "có secret"`.

---

## 3. Bảng cờ theo nhóm

**Output**

| Cờ | Ý nghĩa |
|---|---|
| `-j`, `--json` | Mỗi kết quả 1 dòng JSON (stdout); log cũng chuyển sang JSON (stderr) |
| `--github-actions` | In annotation `::warning file=…,line=…::` — **không in key** |
| `--sarif` | 1 tài liệu SARIF cuối lần quét (giữ trong RAM tới khi xong) — upload GitHub code scanning |
| `--json-legacy` | Format trước v3 (chỉ git/github/gitlab) — tránh dùng |
| `--no-color` | Tắt màu |
| `--log-level=N` | 0 info … 5 trace; `-1` tắt log. Log đi **stderr**, kết quả đi **stdout** |

**Verify**

| Cờ | Ý nghĩa |
|---|---|
| `--no-verification` | Không gọi API nào → mọi kết quả là unverified (offline / dữ liệu cấm gửi ra ngoài) |
| `--no-verification-cache` | Tắt cache verify (mặc định cùng 1 key chỉ verify 1 lần mỗi lần quét) |
| `--allow-verification-overlap` | Cho phép verify cùng chuỗi qua nhiều detector |
| `--detector-timeout=30s` | Thời gian tối đa mỗi detector cho 1 chunk |
| `--verifier`, `--custom-verifiers-only` | Nâng cao: trỏ verify của detector built-in sang endpoint riêng (chỉ detector hỗ trợ tuỳ biến endpoint). Hiếm khi cần |

**Lọc**

| Cờ | Ý nghĩa |
|---|---|
| `--results=…` | §1 |
| `--include-detectors` / `--exclude-detectors` | §4 |
| `--filter-unverified` | Mỗi chunk mỗi detector chỉ giữ unverified đầu tiên |
| `--filter-entropy=3.0` | Bỏ unverified có Shannon entropy thấp (chuỗi kém ngẫu nhiên) |
| `--no-ignore-tag` | Báo cả dòng có `trufflehog:ignore` (audit lại thứ đã chấp nhận) |
| `--drop-unverified-jwt-results` | Bỏ JWT unverified không có lỗi verify (JWT rất nhiều trong app web) |
| `--deduplication-cache-size=5000` | Cache khử trùng lặp; `0` = tắt |

**Hiệu năng & file đặc biệt**

| Cờ | Ý nghĩa |
|---|---|
| `--concurrency=N` | Số worker, mặc định = số CPU (tự về 1 nếu có `--since-commit`) |
| `--force-skip-binaries` / `--force-skip-archives` | Bỏ qua file nhị phân / file nén (zip, tar…) cho nhanh |
| `--archive-max-size=4MB` · `--archive-max-depth=N` · `--archive-timeout=30s` | Giới hạn giải nén |
| `--max-decode-depth=5` | Số lớp giải mã lồng nhau (base64 trong utf16…); `1` = 1 lượt |
| `--print-avg-detector-time` | In detector nào chậm |
| `--profile` | Mở pprof ở `:18066` (debug hiệu năng) |

**Khác**

| Cờ | Ý nghĩa |
|---|---|
| `--config=file.yaml` | Custom detector (`detectors:`) và/hoặc source cho `multi-scan` |
| `--no-update` | Không gọi `oss.trufflehog.org` kiểm tra/tự cập nhật — **luôn bật trong CI** |
| `--user-agent-suffix=…` | Thêm hậu tố User-Agent cho request verify (để bên được gọi nhận diện) |

---

## 4. Chọn detector

```bash
--exclude-detectors=JWT                     # tên lấy từ trường DetectorName, không phân biệt hoa thường
--include-detectors=AWS,Github,Stripe,OpenAI
--include-detectors=all                     # mặc định
```

- Nhận **tên** hoặc **ID số** (trường `DetectorType` trong JSON), và **khoảng** ID.
- Exclude thắng include khi trùng.
- Đã test: `--exclude-detectors=github` → 0 kết quả GitHub; `--include-detectors=AWS,Stripe` → bỏ hết GitHub.

Một số tên hay gặp với stack web: `AWS` `GCP` `GCPApplicationDefaultCredentials` `Github` `Gitlab`
`Stripe` `OpenAI` `Anthropic` `Gemini` `Groq` `DeepSeek` `AzureOpenAI` `Vercel` `Netlify` `SupabaseToken`
`Firebase` `FirebaseCloudMessaging` `MongoDB` `Postgres` `Redis` `SQLServer` `JDBC` `URI` `PrivateKey` `JWT`
`SendGrid` `Mailgun` `Resend` `Twilio` `Slack` `SlackWebhook` `DiscordWebhook` `DiscordBotToken`
`TelegramBotToken` `SentryToken` `SentryOrgToken` `CloudflareApiToken` `NpmToken` `Dockerhub` `Shopify`
`HuggingFace` `Pinecone` `LangSmith` `CustomRegex`.

---

## 5. File include/exclude đường dẫn (`-i` / `-x`)

Dùng cho `git`, `github`, `gitlab`, `filesystem`. Mỗi dòng 1 **regex RE2** (cú pháp của Go, không
lookahead), không anchor = khớp ở bất kỳ vị trí nào trong đường dẫn. Dòng trống và dòng bắt đầu bằng
`#` bị bỏ qua. Đường dẫn bị loại nếu khớp **bất kỳ** dòng exclude; nếu có file include thì phải khớp
ít nhất 1 dòng include.

Đã test trên v3.99.2:

| Viết kiểu glob | Kết quả |
|---|---|
| `*.min.js`, `node_modules/**`, `**/*.test.ts` | ❌ TruffleHog **dừng ngay**: `can not compile regular expression` |
| `package-lock.json` | ⚠️ Chạy được nhưng `.` là "ký tự bất kỳ" — nên escape `\.` |

File mẫu đúng (copy nguyên văn — dấu `|` ở đây là "hoặc" của regex):

```text
# thư mục
node_modules/
\.git/
\.next/cache/
coverage/
# file minified + lock file
\.min\.js$
(^|/)(package-lock\.json|pnpm-lock\.yaml|yarn\.lock)$
# file test
(^|/)__tests__/
\.(test|spec)\.[jt]sx?$
```

> Thay vì `-x` khi quét `git`, có thể dùng `--exclude-globs='node_modules/**,*.min.js'` — cái này
> **đúng là glob** và nhanh hơn. Nguồn `docker` thì `--exclude-paths` lại là danh sách phân cách dấu phẩy.

---

## 6. Định dạng output

| Định dạng | In key thật? | Dùng cho |
|---|---|---|
| Mặc định (text màu) | **Có** (`Raw result:`) | Chạy tay ở máy mình |
| `--json` | **Có** (`Raw`, `RawV2`, `SecretParts`) | Script, `jq`, lưu báo cáo nội bộ có kiểm soát |
| `--github-actions` | Không — chỉ "Found verified Github result" + file:line | Log CI public |
| `--sarif` | Không — chỉ hash trong fingerprint | GitHub code scanning (tab Security, annotation trên PR) |

Banner `🐷🔑🐷 TruffleHog. Unearth your secrets.` in ra **stderr** và không có ở `--json`/`--sarif`.
Chỉ thấy banner rồi thoát = không tìm thấy gì.

---

## 7. JSON schema — đọc từng trường

Một dòng thật (git, đã thay giá trị key):

```json
{
  "SourceMetadata": { "Data": { "Git": {
    "commit": "f63d2d26d866666fe425d31815562a5edd84a0d9",
    "file": "feat.js", "line": 1,
    "email": "dev <dev@company.vn>",
    "repository": "file:///path/to/repo",
    "timestamp": "2026-10-09 01:58:11 +0000"
  } } },
  "SourceType": 16, "SourceName": "trufflehog - git",
  "DetectorType": 8, "DetectorName": "Github",
  "DetectorDescription": "GitHub is a platform for version control…",
  "DecoderName": "PLAIN",
  "Verified": false,
  "VerificationFromCache": false,
  "Raw": "ghp_…", "RawV2": "", "Redacted": "",
  "ExtraData": {
    "rotation_guide": "https://howtorotate.com/docs/tutorials/github/",
    "token_type": "Personal Access Token (classic)", "version": "2"
  },
  "SecretParts": { "key": "ghp_…" }
}
```

| Trường | Ý nghĩa |
|---|---|
| `SourceMetadata.Data.<Nguồn>` | Vị trí: `Git{commit,file,line,email,timestamp}`, `Filesystem{file,line}`, `Docker{…}`, `Stdin{}` (trống)… |
| `commit: "Staged"` | Thay đổi đang trong `git add`, chưa commit |
| `DetectorName` | Loại key → dùng cho `--exclude-detectors` và tra cách rotate |
| `DecoderName` | `PLAIN` hoặc `BASE64`/`UTF16`/`ESCAPED_UNICODE`… = key bị mã hoá trong file |
| `Verified` + `VerificationError` | `true` = sống · có `VerificationError` = unknown · còn lại = unverified |
| `Raw`, `RawV2`, **`SecretParts`** | **Đều chứa secret thật** — xoá cả ba trước khi chia sẻ |
| `Redacted` | Bản che bớt (chỉ một số detector điền, vd. AWS key ID) |
| `ExtraData.rotation_guide` | Link hướng dẫn rotate (howtorotate.com) — dùng ngay trong incident |
| `ExtraData` khác | Thông tin bổ sung: account AWS, ARN, loại token, `name` của custom detector… |

---

## 8. Công thức `jq` (đã chạy thử)

```bash
trufflehog git file://. --json --no-update 2>/dev/null > findings.jsonl   # log → /dev/null, kết quả → file

# Bảng gọn: detector | file | line | 4 ký tự đầu — an toàn để dán vào ticket
jq -r '[.DetectorName,
        (.SourceMetadata.Data.Git.file // .SourceMetadata.Data.Filesystem.file // "-"),
        (.SourceMetadata.Data.Git.line // .SourceMetadata.Data.Filesystem.line // "-"),
        (if .Verified then "VERIFIED" elif .VerificationError then "unknown" else "unverified" end),
        (.Raw[0:4] + "…")] | @tsv' findings.jsonl

# Chỉ verified
jq -c 'select(.Verified)' findings.jsonl

# Unknown + lý do lỗi verify
jq -c 'select(.VerificationError != null) | {DetectorName, VerificationError}' findings.jsonl

# Đếm theo loại key
jq -s 'group_by(.DetectorName) | map({detector: .[0].DetectorName, count: length})' findings.jsonl

# Bản đã khử secret để lưu/chia sẻ
jq -c 'del(.Raw, .RawV2, .SecretParts)' findings.jsonl > findings.redacted.jsonl

# Link rotate cho từng loại key đã tìm thấy
jq -r 'select(.ExtraData.rotation_guide) | "\(.DetectorName)\t\(.ExtraData.rotation_guide)"' findings.jsonl | sort -u
```

`findings.jsonl` chứa key thật → không commit, không upload artifact public; xoá sau khi xử lý xong.
