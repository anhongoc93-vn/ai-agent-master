# TruffleHog — Xử lý khi đã lộ secret

> Nguyên tắc số 1: **thu hồi key trước, dọn code/lịch sử sau.** Xoá commit, force-push, xoá file
> không làm key chết — fork, clone của người khác, cache GitHub, log CI, image đã build vẫn giữ bản sao.
> Key chỉ hết nguy hiểm khi nhà cung cấp đã **vô hiệu hoá** nó.

## Mục lục

1. [Phân loại kết quả — làm gì với từng loại](#1-phân-loại-kết-quả)
2. [Playbook 6 bước (copy làm checklist)](#2-playbook-6-bước)
3. [Rotate theo từng loại key (stack web)](#3-rotate-theo-từng-loại-key)
4. [Key "public by design" — không phải sự cố](#4-key-public-by-design)
5. [`trufflehog analyze` — key này làm được gì?](#5-trufflehog-analyze)
6. [Dọn lịch sử git (sau khi đã rotate)](#6-dọn-lịch-sử-git)
7. [Báo cáo sự cố mẫu](#7-báo-cáo-sự-cố-mẫu)
8. [Khi AI agent xử lý kết quả](#8-khi-ai-agent-xử-lý-kết-quả)

---

## 1. Phân loại kết quả

```mermaid
flowchart TD
    A["Kết quả TruffleHog"] --> B{"Verified?"}
    B -->|"true"| P1["🔴 P1 — key SỐNG<br/>rotate trong vài phút"]
    B -->|"false"| C{"Có VerificationError?"}
    C -->|"có (unknown)"| P2["🟠 P2 — kiểm tra tay<br/>coi như sống tới khi chứng minh ngược lại"]
    C -->|"không (unverified)"| D{"Là key thật của mình?<br/>(không phải test/giả/đã chết)"}
    D -->|"có / không chắc"| P3["🟡 P3 — xác nhận đã chết,<br/>dọn khỏi code"]
    D -->|"key test / mẫu / public by design"| P4["⚪ Ghi nhận, ignore có lý do"]
```

| Mức | Thời hạn gợi ý | Hành động |
|---|---|---|
| 🔴 verified | Ngay (phút) | Playbook đủ 6 bước |
| 🟠 unknown | Trong ngày | Thử lại verify / kiểm tra tay → nếu sống thì như 🔴 |
| 🟡 unverified (key thật) | Trong sprint | Xác nhận đã thu hồi; xoá khỏi code; cân nhắc dọn lịch sử |
| ⚪ test/giả/public | — | `trufflehog:ignore` **sau secret cùng dòng**, kèm lý do trong PR |

Repo **public** → coi mọi key thật là đã bị bot quét trong vài phút sau khi push, kể cả khi unverified
lúc này (có thể verify thất bại vì lý do tạm thời).

---

## 2. Playbook 6 bước

```
- [ ] 1. KHOANH VÙNG  — liệt kê key: loại (DetectorName), vị trí (file/line/commit), từ khi nào (timestamp),
                         repo public hay private. KHÔNG dán giá trị key vào ticket/chat.
- [ ] 2. THU HỒI      — vào dashboard nhà cung cấp: tạo key mới → cập nhật nơi dùng → vô hiệu hoá key cũ.
                         Link hướng dẫn: trường ExtraData.rotation_guide trong output --json (howtorotate.com).
- [ ] 3. THAY THẾ     — key mới đặt trong biến môi trường / secret manager (Vercel/Netlify env, GitHub
                         Secrets, Doppler, Vault…). Redeploy mọi môi trường dùng key.
- [ ] 4. ĐÁNH GIÁ     — xem audit log của nhà cung cấp trong khoảng [thời điểm lộ → thời điểm thu hồi]:
                         có request lạ? tạo tài nguyên? rút tiền? đọc dữ liệu? Dùng `trufflehog analyze`
                         (§5) để biết key cũ có quyền gì → phạm vi ảnh hưởng.
- [ ] 5. DỌN DẸP      — xoá key khỏi code (thay bằng process.env.X). Cân nhắc dọn lịch sử git (§6).
                         Dọn bản sao khác: log CI, artifact, image Docker, bundle đã deploy, Postman, wiki.
- [ ] 6. CHẶN TÁI DIỄN — hook + CI (ci-precommit.md); chạy lại TruffleHog → sạch; ghi báo cáo (§7).
```

Thứ tự bước 2–3 khi **không được downtime**: tạo key mới → deploy key mới → kiểm tra app chạy → mới
thu hồi key cũ. Khi key **verified trên repo public**: thu hồi ngay, chấp nhận downtime ngắn.

---

## 3. Rotate theo từng loại key

Menu của từng dashboard thay đổi theo thời gian — ưu tiên link `ExtraData.rotation_guide` trong output
`--json` (TruffleHog tự gắn cho nhiều detector), dưới đây là chỗ cần tìm và điểm hay quên.

| `DetectorName` | Thu hồi ở đâu | Hay quên |
|---|---|---|
| `Github` / `Gitlab` | Settings → Developer settings / Access tokens → xoá token | Kiểm tra token có quyền `repo`/`workflow`/`admin:org`; xem audit log org |
| `AWS` | IAM → user → Security credentials → **Deactivate** rồi Delete access key | CloudTrail theo access key ID; EC2/Lambda lạ ở mọi region (đào coin) |
| `GCP` / `GCPApplicationDefaultCredentials` | IAM → Service accounts → Keys → xoá key | File JSON service account (cả Firebase Admin SDK) = quyền theo role của SA |
| `Stripe` (`sk_live_`/`rk_live_`) | Developers → API keys → Roll key | Webhook signing secret là secret riêng; xem log thanh toán/refund lạ |
| `OpenAI` / `Anthropic` / `Gemini` / `Groq` / `DeepSeek` | Trang API keys → revoke | Đặt giới hạn chi tiêu; xem usage tăng đột biến |
| `SupabaseToken` / key `service_role`, `sb_secret_` | Project settings → API keys / access tokens → tạo mới, tắt cũ | `service_role` **bỏ qua RLS** = toàn quyền DB |
| `Postgres` / `MongoDB` / `Redis` / `URI` / `JDBC` / `SQLServer` | Đổi mật khẩu user DB (Neon, Supabase, Atlas…) | Siết IP allowlist; kiểm tra bảng/collection lạ, dump dữ liệu |
| `Vercel` / `Netlify` / `Dockerhub` / `NpmToken` | Account → Tokens → xoá | npm: kiểm tra có **phiên bản package lạ** được publish không |
| `CloudflareApiToken` | My Profile → API Tokens → Roll/Delete | DNS record lạ, Worker lạ |
| `SlackWebhook` / `DiscordWebhook` | Xoá webhook trong cấu hình app/kênh, tạo webhook mới | Webhook lộ = ai cũng spam/phishing vào kênh được |
| `TelegramBotToken` | @BotFather → `/revoke` | Cập nhật token mới cho bot server |
| `SendGrid` / `Mailgun` / `Resend` / `Twilio` | Trang API keys → xoá; Twilio: rotate Auth Token | Email/SMS spam gửi bằng tài khoản bạn; domain bị đánh spam |
| `SentryToken` / `SentryOrgToken` | Settings → Auth tokens → xoá | DSN của Sentry **không** phải secret (§4) |
| `JWT` / `JWT_SECRET` của chính app | Đổi secret ký token | Mọi phiên đăng nhập bị đăng xuất; nên có `kid` để xoay êm — xem [auth-flow](../../../references/auth-flow.md) |
| `PrivateKey` | SSH: gỡ khỏi `authorized_keys`, deploy keys; TLS: thu hồi + cấp lại cert | Kiểm tra key dùng ở server nào (`ExtraData`) |
| `CustomRegex` | Theo quy trình nội bộ của hệ thống phát hành key | — |

---

## 4. Key "public by design"

Những thứ sau **sinh ra để nằm trong frontend** — thấy trong bundle không phải sự cố, nhưng phải được
**giới hạn quyền** đúng cách:

| Thứ | Vì sao ổn | Phải làm |
|---|---|---|
| Firebase web `apiKey` (`AIza…` trong `firebaseConfig`) | Chỉ định danh project | Firestore/Storage Security Rules + App Check |
| Stripe `pk_live_…` (publishable) | Chỉ tạo token thanh toán | Không bao giờ đặt `sk_live_` vào frontend |
| Supabase `anon` / `sb_publishable_…` | Quyền theo RLS | Bật RLS cho **mọi** bảng |
| Google Maps browser key | Giới hạn được | Restrict HTTP referrer + chỉ bật API cần |
| Sentry DSN, PostHog `phc_…`, Algolia search-only key | Chỉ ghi event / chỉ đọc search | Không dùng admin key ở frontend |

Phép thử nhanh: biến có tiền tố `NEXT_PUBLIC_`/`VITE_`/`REACT_APP_`/`PUBLIC_` → **mặc định là công
khai**. Secret server (`sk_live_`, `service_role`, DB URL, OpenAI key) không bao giờ được mang tiền tố đó.

---

## 5. `trufflehog analyze`

Gửi **nhiều** request bằng key để liệt kê: thuộc user/org nào, quyền gì, truy cập được tài nguyên nào
→ biết phạm vi ảnh hưởng trước khi rotate.

```bash
trufflehog analyze      # mở giao diện tương tác: chọn loại key → dán key
```

- **Chỉ chạy được trong terminal tương tác.** Không có TTY (CI, script, Bash của AI agent) → lỗi
  `invalid command: analyze` (đã test). AI agent phải **nhờ người dùng tự chạy** trong terminal của họ —
  cũng tốt, vì key không đi qua context của agent.
- Chỉ dùng với key **của bạn/tổ chức bạn** — đây là truy cập tài nguyên bằng credential.
- Hỗ trợ (theo source v3.99.2): airbrake, airtable, anthropic, asana, bitbucket, databricks, datadog,
  digitalocean, dockerhub, dropbox, elevenlabs, fastly, figma, github, gitlab, groq, huggingface, jira,
  launchdarkly, mailchimp, mailgun, monday, mux, mysql, netlify, ngrok, notion, openai, opsgenie, plaid,
  planetscale, postgres, posthog, postman, privatekey, sendgrid, shopify, slack, sourcegraph, square,
  stripe, twilio.

---

## 6. Dọn lịch sử git

**Chỉ làm sau khi key đã bị thu hồi.** Mục đích là vệ sinh (tránh scanner báo mãi, tránh người mới
copy nhầm), không phải để "cứu" key.

```bash
brew install git-filter-repo            # hoặc: pip install git-filter-repo
git clone git@github.com:org/web.git web-clean && cd web-clean

# File thay thế: mỗi dòng "chuỗi_cần_xoá==>thay_bằng". Đặt NGOÀI repo, xoá ngay sau khi dùng.
printf '%s==>%s\n' 'ghp_GiaTriKeyDaLo' 'REMOVED_SECRET' > ../replacements.txt
git filter-repo --replace-text ../replacements.txt
rm ../replacements.txt

git remote add origin git@github.com:org/web.git          # filter-repo gỡ remote để tránh push nhầm
git push --force --all && git push --force --tags
trufflehog git file://. --results=verified,unknown,unverified --no-update   # xác nhận đã sạch
```

Sau force-push:
- Mọi người **clone lại** (đừng pull vào bản cũ — sẽ đẩy lịch sử bẩn trở lại).
- Tắt tạm branch protection để force-push, bật lại ngay sau đó.
- GitHub vẫn giữ commit cũ qua ref của PR (`refs/pull/*`) và có thể truy cập qua SHA từ fork → cần
  liên hệ GitHub Support để xoá cached views nếu dữ liệu nhạy cảm (đây là lý do bước 2 luôn đi trước).
- Muốn kiểm tra commit "đã xoá" còn truy cập được không: `trufflehog github-experimental --repo … --object-discovery`.

Key chỉ nằm trong file chưa push (mới commit local) → đơn giản hơn: `git reset --soft HEAD~1`, sửa file,
commit lại. Chưa push thì chưa lộ, không cần rotate (trừ khi đã chia sẻ bằng đường khác).

---

## 7. Báo cáo sự cố mẫu

```markdown
## Sự cố: lộ <loại key> — <YYYY-MM-DD>
- Phát hiện: TruffleHog <nguồn: CI/hook/quét định kỳ>, kết quả <verified/unknown/unverified>
- Vị trí: <repo>/<file>:<line>, commit <sha 8 ký tự>, push lúc <thời điểm>; repo <public/private>
- Key: <DetectorName>, 4 ký tự đầu <xxxx>…   (KHÔNG ghi giá trị đầy đủ)
- Thời gian phơi nhiễm: <lúc push> → <lúc thu hồi> = <N phút/giờ>
- Đã làm: thu hồi lúc <..>, key mới triển khai lúc <..>, audit log: <không thấy truy cập lạ / thấy …>
- Phạm vi quyền của key (analyze): <…>
- Dọn dẹp: code ✅ · lịch sử git <có/không> · log CI/artifact/image <…>
- Phòng ngừa: <hook/CI đã bật, rule mới…>
```

---

## 8. Khi AI agent xử lý kết quả

- Đọc output bằng `jq` và chỉ trích `DetectorName`, file, line, commit, trạng thái, `Raw[0:4]` —
  **không** in lại `Raw`/`RawV2`/`SecretParts` vào câu trả lời, commit message, PR, file báo cáo.
- Không tự gọi API bằng key tìm được ngoài cơ chế verify của TruffleHog; không tự chạy `analyze`
  (cũng không chạy được vì cần TTY).
- Không tự rotate/xoá key ở dashboard hay force-push lịch sử — đó là hành động không đảo ngược và
  thuộc về chủ hệ thống. Agent chuẩn bị checklist + lệnh, người dùng xác nhận rồi mới làm.
- File `--json` thô chứa key → để trong thư mục tạm, xoá sau khi dùng, không commit.
