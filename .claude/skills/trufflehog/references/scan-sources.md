# TruffleHog — Lệnh quét theo từng nguồn

> Mỗi nguồn dữ liệu là 1 subcommand: `trufflehog <nguồn> [cờ]`. Cờ toàn cục (`--results`, `--json`,
> `--fail`, `--no-update`…) dùng được với mọi nguồn → xem [flags-output.md](flags-output.md).
> Bản v3.99.2. Không chắc cờ nào → `trufflehog <nguồn> --help`.

## Mục lục

1. [Chọn nguồn nào?](#1-chọn-nguồn-nào)
2. [git — repo local / remote](#2-git--repo-local--remote)
3. [filesystem — thư mục, file, build output](#3-filesystem--thư-mục-file-build-output)
4. [github / gitlab — cả org, issue, PR](#4-github--gitlab--cả-org-issue-pr)
5. [docker — image](#5-docker--image)
6. [s3 / gcs — bucket (kể cả Cloudflare R2, MinIO)](#6-s3--gcs--bucket-kể-cả-cloudflare-r2-minio)
7. [postman — collection, environment](#7-postman--collection-environment)
8. [stdin — log, bundle tải về, output lệnh khác](#8-stdin--log-bundle-tải-về-output-lệnh-khác)
9. [Nguồn khác: jenkins, elasticsearch, huggingface, circleci, travisci, syslog](#9-nguồn-khác)
10. [multi-scan — nhiều nguồn trong 1 file config](#10-multi-scan--nhiều-nguồn-trong-1-file-config)
11. [github-experimental — commit đã xoá / ẩn](#11-github-experimental--commit-đã-xoá--ẩn)

---

## 1. Chọn nguồn nào?

| Câu hỏi của bạn | Nguồn |
|---|---|
| "Repo của tôi đã từng commit key chưa (kể cả commit cũ, branch khác)?" | `git` |
| "PR/nhánh này có thêm key không?" | `git --since-commit main --branch HEAD` |
| "Thư mục này / file chưa commit / bản build có key không?" | `filesystem` |
| "Toàn bộ repo của công ty + issue + PR comment?" | `github --org` / `gitlab` |
| "Image sắp push có nhúng `.env` không?" | `docker` |
| "Bucket upload/backup có file chứa key không?" | `s3` / `gcs` |
| "Collection Postman share cho team có token thật không?" | `postman` |
| "Log, file tải về, output lệnh khác?" | `stdin` |

> `git` quét **diff của từng commit** (thấy cả thứ đã bị xoá ở commit sau). `filesystem` quét
> **trạng thái file hiện tại** (thấy cả file chưa commit và file bị `.gitignore`).

---

## 2. git — repo local / remote

```bash
trufflehog git file://.                                   # repo hiện tại, mọi branch, toàn lịch sử
trufflehog git file:///abs/path/to/repo
trufflehog git https://github.com/org/repo.git            # remote công khai
trufflehog git ssh://github.com/org/private-repo.git      # remote private qua SSH key của máy
trufflehog git file://. --since-commit main --branch HEAD # chỉ commit mới của nhánh so với main
```

| Cờ | Dùng khi |
|---|---|
| `--since-commit <ref>` | Mốc bắt đầu (không gồm chính nó) — thường là `main` hoặc SHA base của PR |
| `--branch <ref>` | Điểm kết thúc — tên nhánh, `HEAD`, hoặc SHA |
| `--max-depth N` | Giới hạn độ sâu commit cần quét |
| `--exclude-globs 'a/**,*.min.js'` | **Glob**, phân cách dấu phẩy, lọc ngay ở `git log` → nhanh |
| `-i file` / `-x file` | File chứa **regex** (mỗi dòng 1 regex) để include/exclude đường dẫn |
| `--bare` | Quét bare repo (vd. trong pre-receive hook phía server) |
| `--clone-path DIR` [`--no-cleanup`] | Đổi chỗ clone tạm (repo to, `/tmp` nhỏ); giữ lại bản clone |
| `--trust-local-git-config` | Bỏ bước clone tạm, quét thẳng — **chỉ với repo bạn tin** (CVE-2025-41390) |
| `--skip-additional-refs` | Mặc định khi clone, TruffleHog lấy **mọi** ref (gồm `refs/pull/*` của GitHub); cờ này chỉ lấy ref thường → nhanh hơn, nhưng bỏ sót commit chỉ nằm trong PR |

Lưu ý:
- Repo local luôn được **clone ra thư mục tạm** trước khi quét để chặn git config độc → repo vài GB
  cần chỗ trống tương ứng.
- Khi `--since-commit` được đặt, TruffleHog tự ép `concurrency=1` để giữ thứ tự — bình thường.
- Commit `Staged` = thay đổi đang trong `git add` (TruffleHog đọc index). Thay đổi **chưa add** không được quét.

---

## 3. filesystem — thư mục, file, build output

```bash
trufflehog filesystem .                                   # thư mục hiện tại (đệ quy)
trufflehog filesystem src/config.ts .env.production       # file cụ thể
trufflehog filesystem --directory=apps/web --directory=apps/api
trufflehog filesystem dist -x .trufflehog-exclude --results=verified,unknown --fail
```

| Cờ | Ý nghĩa |
|---|---|
| `-i file` / `-x file` | Include/exclude theo **regex**, mỗi dòng 1 regex, dòng `#` là comment |
| `-s N` / `--max-symlink-depth` | Độ sâu theo symlink |

File exclude mẫu cho project web (`.trufflehog-exclude`) — regex RE2, không anchor = khớp ở bất kỳ đâu:

```text
# thư viện + build cache
node_modules/
\.git/
\.next/cache/
\.turbo/
coverage/
# file lock + minified của bên thứ 3
(^|/)(package-lock\.json|pnpm-lock\.yaml|yarn\.lock)$
vendor/.*\.min\.js$
```

**Quét build output — mẹo riêng cho dev web.** Biến `NEXT_PUBLIC_*`, `VITE_*`, `REACT_APP_*`,
`PUBLIC_*` được **inline vào JS** gửi xuống trình duyệt. Lỡ đặt secret server vào đó → nằm trong bundle:

```bash
npm run build
trufflehog filesystem dist --results=verified,unknown --fail          # Vite / CRA
trufflehog filesystem .next/static .next/server --results=verified,unknown --fail   # Next.js
```

Source map (`*.map`) chứa nguyên source gốc — nếu deploy kèm map, quét luôn thư mục chứa nó.

> `filesystem` **không** đọc `.gitignore` → nó quét cả `.env`, `node_modules`, `dist`.
> Key trong `.env` local **chưa commit** là chuyện bình thường; chỉ nguy khi file đó bị commit,
> bundle, hoặc copy vào image.

---

## 4. github / gitlab — cả org, issue, PR

```bash
export GITHUB_TOKEN=ghp_xxx          # token read-only; không có token → rate limit rất chậm
trufflehog github --org=my-company --results=verified,unknown
trufflehog github --repo=https://github.com/my-company/web --issue-comments --pr-comments
trufflehog github --org=my-company --include-repos='my-company/web-*' --exclude-archived
trufflehog github --endpoint=https://github.example.com/api/v3 --org=team   # GitHub Enterprise Server
```

| Cờ github | Ý nghĩa |
|---|---|
| `--org` / `--repo` (lặp được) | Không được dùng **cả hai** cùng lúc |
| `--include-repos` / `--exclude-repos` | Glob theo full name `org/repo`; **chỉ** dùng với `--org` (kèm `--repo` → báo lỗi) |
| `--include-forks` · `--include-members` · `--include-wikis` | Mở rộng phạm vi |
| `--issue-comments` · `--pr-comments` · `--gist-comments` | Quét mô tả + comment (nơi dev hay dán token khi debug) |
| `--comments-timeframe=N` | Chỉ comment trong N ngày gần đây |
| `--exclude-archived` · `--ignore-gists` | Thu hẹp |
| `-i` / `-x` | Lọc đường dẫn bằng file regex như `git` |

```bash
export GITLAB_TOKEN=glpat-xxx        # gitlab BẮT BUỘC token
trufflehog gitlab --group-id=1234 --results=verified,unknown            # group + subgroup
trufflehog gitlab --repo=https://gitlab.com/team/web.git
trufflehog gitlab --endpoint=https://gitlab.company.vn --group-id=12    # self-hosted
```

`--include-repos`/`--exclude-repos` của gitlab cũng là glob theo full name.

---

## 5. docker — image

```bash
trufflehog docker --image myorg/web:1.4.0                   # registry (Docker Hub mặc định)
trufflehog docker --image ghcr.io/myorg/web:1.4.0
trufflehog docker --image docker://web:local                # image trong docker daemon local
trufflehog docker --image file://web.tar                    # image đã `docker save`
trufflehog docker --image a:1 --image b:2                   # nhiều image
trufflehog docker --namespace=myorg --registry-token=$TOKEN # toàn bộ image của 1 namespace
```

| Cờ | Ý nghĩa |
|---|---|
| `--token` / `DOCKER_TOKEN` | Bearer token registry |
| `--exclude-paths a,b` | ⚠️ Ở nguồn docker là **danh sách đường dẫn phân cách dấu phẩy**, không phải file regex |

Lỗi kinh điển của dev web: `COPY . .` mà không có `.dockerignore` → `.env`, `.git` lọt vào image.
Quét image + thêm `.dockerignore` (`.env*`, `.git`, `node_modules`).

---

## 6. s3 / gcs — bucket (kể cả Cloudflare R2, MinIO)

```bash
trufflehog s3 --bucket=my-uploads --results=verified,unknown           # dùng credential AWS có sẵn
trufflehog s3 --role-arn=arn:aws:iam::123:role/scanner                 # assume role, quét mọi bucket role thấy
trufflehog s3 --bucket=assets --endpoint=https://<account>.r2.cloudflarestorage.com --region=auto
trufflehog s3 --bucket=backup --endpoint=http://minio.internal:9000
trufflehog s3 --bucket=b --include-prefix=configs/ --exclude-extension=zip --exclude-extension=mp4
```

| Cờ s3 | Ghi nhớ |
|---|---|
| `--key` `--secret` `--session-token` | Hoặc env `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` / `AWS_SESSION_TOKEN` |
| `--cloud-environment` | Dùng IAM role của máy (EC2/ECS) |
| `--bucket` vs `--ignore-bucket` | Không dùng cùng lúc |
| `--include-prefix` / `--exclude-prefix` | So khớp **theo chữ** (không glob), `log` khớp cả `logs/` lẫn `logs-archive/`; exclude thắng include |
| `--include-extension` / `--exclude-extension` | Viết **không có dấu chấm**; không dùng cùng lúc; chỉ đuôi cuối (`backup.tar.gz` → `gz`) |
| `--max-object-size` | Mặc định `250MB` |

Bẫy: `--include-extension=yaml,tf` sẽ **bỏ qua `.env`** (đuôi của `.env` là `env`) → thêm `--include-extension=env`.

```bash
trufflehog gcs --project-id=my-proj --cloud-environment --results=verified
trufflehog gcs --without-auth --include-buckets=public-bucket       # bucket public
```

---

## 7. postman — collection, environment

Dev web hay export/share collection kèm biến môi trường chứa token thật.

```bash
export POSTMAN_TOKEN=PMAK-xxx
trufflehog postman --workspace-id=<id> --results=verified,unknown
trufflehog postman --collection-id=<id> --environment=<id>
# không cần token — quét file export local
trufflehog postman --collection-paths=./api.postman_collection.json --environment-paths=./dev.postman_environment.json
```

Chế độ file local chạy không cần token nhưng parser đọc theo cấu trúc export của Postman — trước khi
tin kết quả "0 secret", thử 1 file export có chèn sẵn token test xem có bắt được không.

---

## 8. stdin — log, bundle tải về, output lệnh khác

```bash
docker logs api 2>&1 | trufflehog stdin --results=verified,unknown
kubectl logs deploy/api --since=24h | trufflehog stdin
curl -s https://my-site.com/assets/index-abc123.js | trufflehog stdin     # bundle của CHÍNH site bạn
aws s3 cp s3://bucket/dump.sql.gz - | gunzip -c | trufflehog stdin
```

Kết quả từ stdin **không có file/line** → `trufflehog:ignore` không áp dụng được.

---

## 9. Nguồn khác

```bash
trufflehog jenkins --url https://jenkins.example.com --username admin --password "$JENKINS_PASSWORD"
trufflehog elasticsearch --nodes 10.0.0.3 10.0.0.4 --username u --password "$ES_PASS"
trufflehog elasticsearch --cloud-id "$ES_CLOUD_ID" --api-key "$ES_API_KEY" --index-pattern 'logs-*'
trufflehog huggingface --org my-org --include-discussions --include-prs
trufflehog circleci --token "$CIRCLECI_TOKEN"
trufflehog travisci --token "$TRAVISCI_TOKEN"
trufflehog syslog --address 127.0.0.1:514 --protocol udp --format rfc5424
```

Mọi cờ token/mật khẩu đều đọc được từ biến môi trường (xem `--help`) — ưu tiên env để mật khẩu
không nằm trong shell history.

---

## 10. multi-scan — nhiều nguồn trong 1 file config

```yaml
# trufflehog.yaml
sources:
  - name: web-repo
    type: SOURCE_TYPE_GITHUB
    verify: true
    connection:
      '@type': type.googleapis.com/sources.GitHub
      repositories:
        - https://github.com/my-company/web.git
      unauthenticated: {}
```

```bash
trufflehog multi-scan --config=trufflehog.yaml
```

Định nghĩa `sources:` trong config **chỉ** hợp lệ với `multi-scan` (dùng với subcommand khác → lỗi
`ambiguous configuration`). Cùng file đó có thể chứa `detectors:` (custom detector) — phần này dùng
được với mọi subcommand. Schema đầy đủ cho từng loại source: tài liệu "connect sources" của Truffle Security.

---

## 11. github-experimental — commit đã xoá / ẩn

```bash
trufflehog github-experimental --repo https://github.com/<user>/<repo>.git --object-discovery --delete-cached-data
```

Tìm commit "đã xoá" vẫn truy cập được qua GitHub (Cross Fork Object Reference). Bản alpha, chạy
**20 phút tới vài giờ**, ghi state vào `$HOME/.trufflehog`. Dùng để trả lời: "force-push xoá key rồi —
GitHub còn giữ không?" (thường là **còn** → càng chứng minh phải rotate).
