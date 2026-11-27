---
name: trufflehog
description: Tìm và xử lý secret bị lộ (API key, token, mật khẩu DB, private key) bằng TruffleHog v3 — quét git history, thư mục, build output (dist/.next/source map), Docker image, GitHub/GitLab org, S3/R2, Postman, log qua stdin; tự xác minh key còn sống hay không (verified/unknown/unverified); đọc kết quả, giảm nhiễu, chặn trước khi commit (husky, pre-commit) và trong CI (GitHub Actions, GitLab CI, SARIF); viết custom detector có webhook verify; quy trình xử lý sự cố khi lộ key (rotate trước, dọn lịch sử sau). Kích hoạt khi user nói "trufflehog", "quét secret", "lộ key", "leak token", "commit nhầm .env", "secret scanning", "repo có key không", "chặn commit chứa key", hoặc khi vừa phát hiện một key bị commit/push/bundle ra frontend.
---

# trufflehog — Săn secret bị lộ bằng TruffleHog (viết cho dev web)

> **Một câu:** TruffleHog đọc code, lịch sử git, image, bucket… → tìm chuỗi trông giống secret
> (800+ loại: AWS, Stripe, GitHub, OpenAI, Postgres URI…) → **thử đăng nhập bằng chính key đó**
> để biết nó còn sống hay đã chết.
>
> **Nguồn:** [trufflesecurity/trufflehog](https://github.com/trufflesecurity/trufflehog) @ `0e42739`
> (2026-10-08) · bản **v3.99.2** · AGPL-3.0. Mọi lệnh và "bẫy" trong bộ skill này đã được **chạy thử**
> trên v3.99.2 (macOS arm64) — xem §8. Phiên bản khác → `trufflehog <lệnh> --help` là nguồn sự thật.

---

## 0. Hiểu trong 1 phút

Nghĩ như **ESLint, nhưng cho secret — và còn gọi thử API**.

```mermaid
flowchart LR
    S["Source<br/>git · thư mục · image · S3 · Postman…"] --> C["Chunk<br/>diff / nội dung file"]
    C --> D["Decoder<br/>plain · base64 · utf16 · escaped"]
    D --> K{"Có keyword?<br/>(ghp_, sk_live, AKIA…)"}
    K -->|"không"| X["Bỏ qua (rất nhanh)"]
    K -->|"có"| R["Detector chạy regex"]
    R --> V["Verify: gọi API của<br/>nhà cung cấp"]
    V --> O["Kết quả<br/>verified / unknown / unverified"]
```

| Trạng thái | Nghĩa | Bạn làm gì |
|---|---|---|
| **verified** 🔴 | Đã gọi API, key **còn sống** | Sự cố thật → rotate **ngay** ([incident-response.md](references/incident-response.md)) |
| **unknown** 🟠 | Thử verify nhưng lỗi mạng/API | Kiểm tra tay; coi như sống cho tới khi chứng minh ngược lại |
| **unverified** 🟡 | Trông giống key nhưng verify báo không hợp lệ, hoặc tắt verify | Thường là key chết/giả/test → xem xét, dọn nếu là thật |

Mặc định in cả 3. CI thường dùng `--results=verified,unknown` để chỉ chặn thứ nguy hiểm.

---

## 1. Khi nào dùng — khi nào KHÔNG

| Tình huống | Chọn |
|---|---|
| Nghi ngờ đã commit/push key, cần biết key có còn sống | **TruffleHog** ✅ |
| Chặn dev commit key (local) + chặn PR chứa key (CI) | **TruffleHog** hook + Action ✅ |
| Kiểm tra bundle frontend (`dist/`, `.next/`, `*.map`) có lọt secret không | **TruffleHog filesystem** ✅ |
| Vừa clone repo **lạ**, muốn biết có mã độc/backdoor không | [`/repo-scan`](../../commands/repo-scan.md) (TruffleHog chỉ là 1 bước trong đó) |
| Review lỗ hổng logic trong code của mình (SQLi, IDOR…) | [`/security-review-pro`](../../commands/security-review-pro.md) |
| Tìm `password="..."` chung chung không theo hãng nào | Custom detector ([custom-detectors.md](references/custom-detectors.md)) — mặc định TruffleHog **không** bắt generic để tránh nhiễu |
| Quét hệ thống của **người khác** (org, bucket, site không thuộc bạn) | ❌ Chỉ khi có văn bản cho phép (xem [`/pentest-suite`](../../commands/pentest-suite.md)) |

---

## 2. Cài đặt (chọn 1)

```bash
brew install trufflehog                                   # macOS — dễ nhất
docker run --rm -it -v "$PWD:/pwd" trufflesecurity/trufflehog:latest filesystem /pwd   # không cài gì
# Linux/CI — pin version (khuyên dùng), thêm -v để verify chữ ký cosign
curl -sSfL https://raw.githubusercontent.com/trufflesecurity/trufflehog/main/scripts/install.sh \
  | sh -s -- -b /usr/local/bin v3.99.2
trufflehog --version
```

> ⚠️ Mặc định mỗi lần chạy, binary gửi OS/arch/version/lệnh tới `oss.trufflehog.org` và **có thể
> tự cập nhật chính nó**. Trong CI / khi cần kết quả lặp lại được → luôn thêm `--no-update`.

---

## 3. Quickstart — 6 lệnh dev web hay dùng nhất

```bash
# 1. Quét TOÀN BỘ lịch sử git của repo hiện tại (mọi branch, mọi commit)
trufflehog git file://. --results=verified,unknown

# 2. Chỉ quét các commit của nhánh hiện tại so với main (giống CI/PR)
trufflehog git file://. --since-commit main --branch HEAD --results=verified,unknown --fail

# 3. Quét thư mục (kể cả file CHƯA commit) nhưng bỏ node_modules/.git
printf 'node_modules/\n\\.git/\n' > .trufflehog-exclude      # mỗi dòng là REGEX, không phải glob
trufflehog filesystem . -x .trufflehog-exclude --results=verified,unknown

# 4. Kiểm tra bundle trước khi deploy — bắt key bị inline do NEXT_PUBLIC_/VITE_/REACT_APP_
npm run build && trufflehog filesystem dist --results=verified,unknown --fail   # hoặc .next/

# 5. Quét Docker image trước khi push registry
trufflehog docker --image docker://myapp:latest --results=verified,unknown

# 6. Quét toàn bộ org GitHub (cần token để khỏi bị rate-limit)
GITHUB_TOKEN=ghp_xxx trufflehog github --org=my-company --results=verified,unknown
```

Exit code: `0` sạch · `183` có kết quả (chỉ khi có `--fail`) · `1` lỗi khi quét.
Chi tiết từng nguồn → [scan-sources.md](references/scan-sources.md).

---

## 4. Workflow chuẩn (copy làm checklist)

```
- [ ] 1. Chọn đúng nguồn: repo → `git` (quét cả lịch sử); thư mục/build → `filesystem`; image → `docker`
- [ ] 2. Chạy với --results=verified,unknown trước (ít nhiễu) → rồi mới xem unverified nếu cần audit sâu
- [ ] 3. Đọc kết quả KHÔNG dán raw secret vào chat/issue (§5) — chỉ dùng DetectorName + file + line + commit
- [ ] 4. Có verified/unknown → incident-response: ROTATE trước, dọn code/lịch sử sau
- [ ] 5. Nhiễu → ignore tag đúng chỗ / exclude regex / exclude detector (§7)
- [ ] 6. Chặn tái diễn: pre-commit hook (husky) + GitHub Action (ci-precommit.md)
- [ ] 7. Chạy lại lệnh ở bước 2 → sạch mới coi là xong
```

---

## 5. Luật cứng (an toàn — không thương lượng)

1. **Output chứa secret thật.** Định dạng mặc định in `Raw result:`; `--json` có key ở **3 trường**
   `Raw`, `RawV2`, `SecretParts`. Không dán vào chat, issue, Slack, log CI public. Trong CI dùng `--github-actions` (chỉ in cảnh báo
   file:line, **không** in key) hoặc `--sarif` (chỉ băm key). Khi AI agent báo cáo: chỉ nêu loại key +
   vị trí + 4 ký tự đầu, **không bao giờ** nhắc lại giá trị đầy đủ.
2. **Verify = gửi key tới nhà cung cấp.** Đó là mục đích của tool, nhưng nếu dữ liệu nhạy cảm/khách hàng
   cấm gọi ra ngoài → `--no-verification` (mọi kết quả thành unverified). Private key được kiểm qua
   dịch vụ `keychecker.trufflesecurity.com` (gửi fingerprint public key, không gửi private key).
3. **Lộ key → ROTATE trước, xoá lịch sử sau.** Xoá commit/force-push **không** giết key: fork, cache,
   mirror, CI log, máy dev khác vẫn còn. Key chỉ an toàn khi đã bị thu hồi phía nhà cung cấp.
4. **Chỉ quét thứ bạn sở hữu hoặc được phép.** Org/bucket/site của người khác = cần văn bản cho phép.
5. **Repo lạ → không dùng `--trust-local-git-config`.** Mặc định TruffleHog clone repo local ra thư mục
   tạm để chặn git config độc (CVE-2025-41390); cờ này tắt lớp bảo vệ đó.
6. **Không tắt hook để "commit cho kịp"** (`git commit --no-verify`) khi hook báo verified — dừng lại xử lý.

---

## 6. Đọc kết quả

Bản text (mặc định):

```
Found verified result 🐷🔑            ← verified | "unverified result 🐷🔑❓"
Detector Type: Github                  ← loại key → tra cách rotate
Decoder Type: PLAIN                    ← BASE64/UTF16… = key bị mã hoá trong file
Raw result: ghp_Ab12…                  ← GIÁ TRỊ THẬT — đừng chia sẻ
Commit: fbc1430…  | Commit: Staged     ← "Staged" = đang nằm trong git add, chưa commit
File: src/config.ts
Line: 4
```

Muốn xử lý bằng máy → `--json` (mỗi dòng 1 object) + `jq`. Schema, công thức jq (lọc verified, gom
theo file, ẩn Raw) và bảng mọi cờ → [flags-output.md](references/flags-output.md).

---

## 7. Giảm nhiễu (false positive) — đúng cách

| Muốn | Cách | Lưu ý |
|---|---|---|
| Chỉ thấy thứ nguy hiểm | `--results=verified,unknown` | Cách giảm nhiễu số 1 |
| Bỏ qua 1 dòng đã chấp nhận rủi ro | Comment `trufflehog:ignore` **sau** secret, **cùng dòng** | Đặt ở dòng trên hoặc trước secret → **không có tác dụng** (đã test). Chỉ git/github/gitlab/filesystem… có số dòng mới dùng được |
| Bỏ thư mục/file (git, filesystem, github, gitlab) | `-x file.txt`, mỗi dòng **1 regex RE2** | Viết glob như `*.min.js` → **crash** `no argument for repetition operator`. Đúng: `\.min\.js$` |
| Bỏ đường dẫn nhanh khi quét git | `--exclude-globs='node_modules/**,*.min.js'` | Đây mới là **glob**, lọc ngay ở `git log` → nhanh hơn `-x` |
| Bỏ hẳn 1 loại detector | `--exclude-detectors=JWT` (tên trong `DetectorName`, không phân biệt hoa thường) | Ưu tiên hơn `--include-detectors` |
| Chỉ chạy vài detector | `--include-detectors=AWS,Stripe,Github` | Hữu ích khi audit nhanh |
| Lọc unverified ít ngẫu nhiên | `--filter-entropy=3.0` | Chỉ ảnh hưởng unverified |
| Xem lại những dòng đã ignore | `--no-ignore-tag` | Dùng khi audit định kỳ |

---

## 8. Bẫy hay gặp (đã chạy thử trên v3.99.2)

| Bẫy | Thực tế | Cách xử lý |
|---|---|---|
| `filesystem` quét cả `node_modules`, `dist`, `.env` | Không đọc `.gitignore` | Dùng `git` để audit repo; `filesystem` thì kèm `-x`. Thấy key trong `.env` local **chưa commit** = bình thường, chỉ nguy nếu file bị commit/bundle |
| Hook tự nhận (husky/pre-commit/`TRUFFLEHOG_PRE_COMMIT=1`) chặn cả **unverified** | Doc nói chỉ verified+unknown, nhưng bản 3.99.2 vẫn exit `183` với unverified | Truyền cờ tường minh (dòng dưới) — cờ của bạn được tôn trọng |
| Lệnh hook thủ công trong doc chính thức: `--since-commit HEAD` (không `--branch`) | Quét luôn commit ở **branch khác + stash** → chặn commit oan | Luôn dùng `--since-commit HEAD --branch HEAD --results=verified,unknown --fail` |
| Hook không thấy thay đổi chưa `git add` | Chỉ quét **staged** | `git add` rồi mới `git commit`; tránh `git commit -am` |
| `--fail` mà không có `--results` | Exit 183 cả với unverified | Luôn đi cặp `--results=verified,unknown --fail` trong CI |
| Action báo `BASE and HEAD commits are the same` / không quét gì | Checkout thiếu lịch sử | `actions/checkout` với `fetch-depth: 0` |
| Action chạy trên runner macOS/Windows lỗi | Action dùng `docker run` | Dùng `runs-on: ubuntu-latest` |
| Quét org GitHub chậm "vô tận" | Không token → rate limit | `--token` hoặc `GITHUB_TOKEN` |
| Repo local to, đầy ổ `/tmp` | Repo local được clone ra temp trước khi quét | `--clone-path=<thư mục khác>` |
| Key test dạng `..._EXAMPLE_...` không được báo | Bị lọc false-positive theo từ khoá | Fixture test dùng chuỗi trông ngẫu nhiên |
| `--since-commit` làm quét chậm | Ép `concurrency=1` để giữ thứ tự | Bình thường — CI chỉ quét vài commit nên vẫn nhanh |
| `docker` tag sai | Tag image **không có** chữ `v`: `ghcr.io/trufflesecurity/trufflehog:3.99.2` | Action input `version: 3.99.2` |
| `docker run … trufflehog <args>` hành xử lạ | Entrypoint của image tách **tham số cuối** theo khoảng trắng qua bash | Để cờ đơn giản (vd. `--no-update`) ở cuối cùng |
| AI agent chạy `trufflehog analyze` báo `invalid command: analyze` | `analyze` là giao diện tương tác, cần TTY | Nhờ người dùng tự chạy trong terminal của họ |

---

## 9. Bản đồ topic → file (đọc khi cần)

| Cần | Đọc |
|---|---|
| Lệnh + cờ cho từng nguồn: git, github, gitlab, filesystem, docker, s3/R2/MinIO, gcs, postman, jenkins, elasticsearch, huggingface, stdin, multi-scan | [references/scan-sources.md](references/scan-sources.md) |
| Bảng cờ toàn cục, 4 loại `--results`, exit code, JSON schema, công thức `jq`, file include/exclude | [references/flags-output.md](references/flags-output.md) |
| Husky / pre-commit framework / hook toàn máy, GitHub Actions (PR, quét định kỳ, SARIF), GitLab CI, quét build output | [references/ci-precommit.md](references/ci-precommit.md) |
| Bắt key nội bộ / mật khẩu generic: YAML detector, bộ lọc, webhook verify (Node), test detector | [references/custom-detectors.md](references/custom-detectors.md) |
| Đã lộ key: phân loại, rotate theo từng hãng, `trufflehog analyze`, dọn git history, key "public by design" | [references/incident-response.md](references/incident-response.md) |

---

## 10. Anti-patterns

- Chạy `filesystem .` trên project web rồi hoảng vì 300 kết quả trong `node_modules`/`.env` → dùng `git` hoặc `-x`.
- Chỉ xoá dòng chứa key rồi commit "remove key" → key **vẫn nằm trong lịch sử** và **vẫn sống**. Phải rotate.
- Dán output `--json` vào ticket/Slack để "nhờ xem giúp" → tự lộ key lần 2.
- Bật `--no-verification` trong CI rồi `--fail` → chặn PR vì key test/chết, dev chán và tắt hook.
- Viết `-x` theo kiểu `.gitignore` (glob) → TruffleHog chết ngay khi khởi động.
- Đặt `// trufflehog:ignore` ở dòng phía trên secret → không có tác dụng.
- Dùng action `trufflesecurity/trufflehog@main` không pin → mỗi lần chạy một phiên bản khác, khó tái hiện. Pin tag/SHA.
- Đưa secret server vào biến `NEXT_PUBLIC_*`/`VITE_*` "cho tiện" → bị inline vào JS gửi cho mọi người dùng.

---

## 11. Xong khi

- [ ] Lệnh quét cuối (cùng nguồn, cùng cờ) trả exit `0` hoặc chỉ còn kết quả đã ignore có lý do.
- [ ] Mọi key verified/unknown đã **thu hồi phía nhà cung cấp** và thay bằng key mới đặt trong env/secret manager.
- [ ] Có hook local **và** check CI — cả hai pin version, có `--results=verified,unknown --fail`.
- [ ] Không có raw secret nào trong báo cáo, commit message, ticket, log.

---

## Liên quan

- [`/repo-scan`](../../commands/repo-scan.md) — audit repo lạ trước khi tin (TruffleHog/gitleaks là 1 bước).
- [`/security-review-pro`](../../commands/security-review-pro.md) — review lỗ hổng trong code của mình.
- [`/cicd`](../../commands/cicd.md) — pipeline tổng; gắn job secret-scan vào required checks.
- [auth-flow](../../references/auth-flow.md) — xoay `JWT_SECRET` ảnh hưởng toàn bộ phiên đăng nhập.

## Nguồn & giấy phép

TruffleHog là AGPL-3.0. Dùng CLI/Docker/Action để quét (kể cả cho dự án thương mại) là chạy chương
trình, không kéo theo nghĩa vụ mở mã. **Nhúng thư viện Go của TruffleHog** vào sản phẩm/SaaS rồi phát
hành hoặc cho người dùng tương tác qua mạng thì có nghĩa vụ AGPL — hỏi pháp lý trước. Nội dung skill
này là bản tóm tắt + kinh nghiệm chạy thử, không sao chép mã nguồn.
