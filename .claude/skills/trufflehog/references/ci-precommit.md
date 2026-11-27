# TruffleHog — Chặn secret ở máy dev (hook) và trong CI

> Mục tiêu: key không lọt vào commit (hook), không lọt vào `main` (CI), và key cũ nằm sẵn trong lịch
> sử cũng bị phát hiện (quét định kỳ). Mẫu dưới pin **v3.99.2** — đổi version ở MỘT chỗ khi nâng cấp.

## Mục lục

1. [Chiến lược 3 lớp](#1-chiến-lược-3-lớp)
2. [Lệnh hook chuẩn — và vì sao phải có `--branch HEAD`](#2-lệnh-hook-chuẩn)
3. [Husky (project Node/web)](#3-husky-project-nodeweb)
4. [pre-commit framework](#4-pre-commit-framework)
5. [Hook toàn máy (mọi repo)](#5-hook-toàn-máy-mọi-repo)
6. [GitHub Actions — PR + push](#6-github-actions--pr--push)
7. [GitHub Actions — quét toàn lịch sử định kỳ](#7-github-actions--quét-toàn-lịch-sử-định-kỳ)
8. [GitHub Actions — SARIF lên tab Security](#8-github-actions--sarif-lên-tab-security)
9. [Quét build output trước deploy](#9-quét-build-output-trước-deploy)
10. [GitLab CI](#10-gitlab-ci)
11. [Chạy bằng Docker image — lưu ý tham số cuối](#11-chạy-bằng-docker-image)
12. [Sự cố thường gặp](#12-sự-cố-thường-gặp)

---

## 1. Chiến lược 3 lớp

| Lớp | Ở đâu | Quét gì | Bỏ qua được? |
|---|---|---|---|
| 1. Hook | Máy dev, lúc `git commit` | Chỉ thay đổi **đã `git add`** | Có (`--no-verify`, chưa cài tool) → chỉ là lớp tiện lợi |
| 2. CI trên PR/push | GitHub Actions / GitLab CI | Các commit mới của PR/push | Không — đặt làm **required check** |
| 3. Quét định kỳ | CI theo lịch (tuần) | **Toàn bộ** lịch sử, mọi branch | Không — bắt key cũ + detector mới thêm |

Hook nhanh nhưng không đáng tin tuyệt đối; **CI mới là cổng thật**. Bật thêm GitHub
**push protection** (Settings → Code security) nếu repo có — nó chặn ngay lúc `git push`.

---

## 2. Lệnh hook chuẩn

```bash
trufflehog git file://. --since-commit HEAD --branch HEAD \
  --results=verified,unknown --fail --trust-local-git-config --no-update
```

| Cờ | Vì sao |
|---|---|
| `--since-commit HEAD --branch HEAD` | Khoảng commit rỗng → chỉ quét phần **Staged** |
| `--results=verified,unknown --fail` | Chỉ chặn commit khi key sống/không chắc — không chặn vì key test |
| `--trust-local-git-config` | Repo của chính bạn → bỏ bước clone ra `/tmp`, hook nhanh hơn |
| `--no-update` | Không gọi mạng kiểm tra cập nhật mỗi lần commit |

⚠️ **Đã test trên v3.99.2:**
- Doc chính thức ghi `--since-commit HEAD` **không kèm** `--branch` → TruffleHog quét luôn commit ở
  **branch khác và stash** không nằm trong HEAD → commit của bạn có thể bị chặn vì secret ở nhánh khác.
  Luôn thêm `--branch HEAD`.
- Chế độ "tự nhận" (biến `TRUFFLEHOG_PRE_COMMIT=1`, `PRE_COMMIT=1` của pre-commit framework,
  `HUSKY=1`/`HUSKY_GIT_PARAMS`) chỉ cần `trufflehog git file://.`, **nhưng** vẫn chặn cả kết quả
  unverified (exit 183) dù doc nói chỉ verified+unknown. Truyền cờ tường minh như trên thì cờ của
  bạn được tôn trọng → hành vi đúng như ý.
- Thay đổi **chưa `git add`** không được quét. Dùng `git add …` rồi `git commit`, tránh `git commit -am`.

---

## 3. Husky (project Node/web)

```bash
npm i -D husky && npx husky init      # tạo .husky/pre-commit
```

`.husky/pre-commit`:

```sh
TH_ARGS="--since-commit HEAD --branch HEAD --results=verified,unknown --fail --no-update"

if command -v trufflehog >/dev/null 2>&1; then
  trufflehog git file://. $TH_ARGS --trust-local-git-config
elif command -v docker >/dev/null 2>&1; then
  docker run --rm -v "$(pwd):/workdir" ghcr.io/trufflesecurity/trufflehog:3.99.2 \
    git file:///workdir $TH_ARGS
else
  echo "⚠️  Chưa cài trufflehog (brew install trufflehog) — bỏ qua quét secret ở máy này, CI vẫn quét." >&2
fi
```

- Máy chưa có tool → cảnh báo rồi cho commit (CI là cổng thật). Muốn **bắt buộc** → đổi dòng `echo`
  thành `echo "…" >&2; exit 1`.
- Giữ dòng `npm test` cũ (nếu có) ở trên hoặc dưới tuỳ ý — hook dừng ở lệnh đầu tiên lỗi.
- Thêm script tiện tay vào `package.json`:

```json
{
  "scripts": {
    "secrets:staged": "trufflehog git file://. --since-commit HEAD --branch HEAD --results=verified,unknown --fail --trust-local-git-config --no-update",
    "secrets:history": "trufflehog git file://. --results=verified,unknown --no-update",
    "secrets:build": "trufflehog filesystem dist --results=verified,unknown --fail --no-update"
  }
}
```

---

## 4. pre-commit framework

`.pre-commit-config.yaml`:

```yaml
repos:
  - repo: local
    hooks:
      - id: trufflehog
        name: TruffleHog
        entry: bash -c 'trufflehog git file://. --since-commit HEAD --branch HEAD --results=verified,unknown --fail --trust-local-git-config --no-update'
        language: system
        pass_filenames: false
        stages: ["pre-commit"]
```

```bash
pre-commit install
```

Chạy thử ở "chế độ quan sát" (không chặn): bỏ `--fail`, thêm `verbose: true` vào hook — nếu không
có `verbose`, hook pass và bạn không thấy gì.

---

## 5. Hook toàn máy (mọi repo)

```bash
mkdir -p ~/.git-hooks
cat > ~/.git-hooks/pre-commit <<'EOF'
#!/bin/sh
exec trufflehog git file://. --since-commit HEAD --branch HEAD --results=verified,unknown --fail --trust-local-git-config --no-update
EOF
chmod +x ~/.git-hooks/pre-commit
git config --global core.hooksPath ~/.git-hooks
```

⚠️ `core.hooksPath` toàn cục **thay thế** `.git/hooks` của mọi repo → repo đang dùng hook riêng
(husky v9 tự đặt `core.hooksPath` ở mức repo nên vẫn thắng). Kiểm tra: `git config --get core.hooksPath`.

---

## 6. GitHub Actions — PR + push

`.github/workflows/secret-scan.yml`:

```yaml
name: secret-scan
on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  trufflehog:
    runs-on: ubuntu-latest            # action chạy `docker run` → cần runner Linux
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0              # BẮT BUỘC — thiếu lịch sử thì không có gì để so
      - uses: trufflesecurity/trufflehog@e76dff8a7e57d6df0c60ad8cbf5d5cba505a8fc9  # v3.99.2
        with:
          version: 3.99.2             # tag image KHÔNG có chữ "v"
          extra_args: --results=verified,unknown
```

Action tự làm:
- PR → quét `base.sha..head.sha`; push → quét `before..after`; `schedule`/`workflow_dispatch` → quét **toàn bộ**.
- Tự thêm `--fail --no-update --github-actions` → job đỏ khi có kết quả, log **không in key**,
  annotation hiện ngay dòng code trong tab "Files changed".
- Lấy SHA cho version khác: `git ls-remote https://github.com/trufflesecurity/trufflehog refs/tags/v<X.Y.Z>`.

Đừng thêm `--json` vào `extra_args` — log CI sẽ chứa key thật.

Sau khi workflow chạy được 1 lần: Settings → Branches → rule của `main` → thêm check `trufflehog`
vào **required status checks**.

---

## 7. GitHub Actions — quét toàn lịch sử định kỳ

```yaml
name: secret-scan-full
on:
  schedule:
    - cron: "0 2 * * 1"          # 02:00 UTC thứ Hai hằng tuần
  workflow_dispatch:

permissions:
  contents: read

jobs:
  full-history:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - uses: trufflesecurity/trufflehog@e76dff8a7e57d6df0c60ad8cbf5d5cba505a8fc9  # v3.99.2
        with:
          version: 3.99.2
          extra_args: --results=verified,unknown
```

Với `schedule`/`workflow_dispatch`, action không đặt base/head → quét mọi commit của mọi ref có trong
bản checkout (`fetch-depth: 0` lấy đủ mọi branch + tag). Lớp này bắt được key nằm sẵn trong lịch sử từ
trước khi bật CI, và key mà detector mới (bản TruffleHog mới hơn) nhận ra.

---

## 8. GitHub Actions — SARIF lên tab Security

Kết quả hiện ở tab **Security → Code scanning**, theo dõi "mới / đã sửa" giữa các lần quét. Repo
private cần GitHub Advanced Security / Code Security.

```yaml
permissions:
  contents: read
  security-events: write
steps:
  - uses: actions/checkout@v4
    with:
      fetch-depth: 0
  - name: TruffleHog → SARIF
    run: |
      docker run --rm -v "$PWD:/repo" -w /repo ghcr.io/trufflesecurity/trufflehog:3.99.2 \
        git file:///repo --results=verified,unknown --sarif --no-update > trufflehog.sarif
  - uses: github/codeql-action/upload-sarif@v3
    if: always()
    with:
      sarif_file: trufflehog.sarif
      category: trufflehog
```

SARIF không in key (chỉ hash trong fingerprint). Không có `--fail` → job xanh, cảnh báo nằm trong
code scanning; muốn chặn merge thì dùng thêm workflow §6.

---

## 9. Quét build output trước deploy

Bắt key server bị inline vào bundle qua `NEXT_PUBLIC_*`/`VITE_*`/`REACT_APP_*`:

```yaml
      - run: npm ci && npm run build
      - name: Không cho bundle chứa secret
        run: |
          docker run --rm -v "$PWD:/app" -w /app ghcr.io/trufflesecurity/trufflehog:3.99.2 \
            filesystem dist --results=verified,unknown --fail --github-actions --no-update
```

Next.js: đổi `dist` thành `.next/static .next/server`. Có upload source map (Sentry…) → quét luôn
thư mục chứa `*.map` trước khi upload.

---

## 10. GitLab CI

```yaml
secret-scan:
  stage: test
  image:
    name: ghcr.io/trufflesecurity/trufflehog:3.99.2
    entrypoint: [""]                       # image có entrypoint riêng → phải bỏ để chạy script
  variables:
    GIT_DEPTH: "0"                         # mặc định GitLab clone nông → thiếu lịch sử
  script:
    - trufflehog git file://. --since-commit "$CI_MERGE_REQUEST_DIFF_BASE_SHA" --branch "$CI_COMMIT_SHA"
        --results=verified,unknown --fail --no-update
  rules:
    - if: '$CI_PIPELINE_SOURCE == "merge_request_event"'
```

Log GitLab in định dạng text mặc định (**có** key) — với project public, chuyển sang
`--json | jq -c 'del(.Raw,.RawV2,.SecretParts)'` hoặc giữ job log ở chế độ hạn chế.

---

## 11. Chạy bằng Docker image

```bash
docker run --rm -v "$PWD:/pwd" ghcr.io/trufflesecurity/trufflehog:3.99.2 git file:///pwd --results=verified,unknown --no-update
docker run --rm -v "$HOME/.ssh:/root/.ssh:ro" ghcr.io/trufflesecurity/trufflehog:3.99.2 git ssh://github.com/org/repo --no-update
```

- Image: `trufflesecurity/trufflehog` (Docker Hub) hoặc `ghcr.io/trufflesecurity/trufflehog`; tag
  `3.99.2` hoặc `latest`. Có bản `linux/arm64` (Mac M-series dùng được).
- Entrypoint của image (`/etc/entrypoint.sh`) **tách tham số CUỐI CÙNG theo khoảng trắng qua bash**
  (để phục vụ `extra_args` của Action). Đặt một cờ đơn giản như `--no-update` ở cuối; đừng để tham số
  cuối là thứ có khoảng trắng, dấu `*` hay ký tự shell (vd. `--exclude-globs='…*…'`).
- Image tự đặt `git safe.directory '*'` → mount repo của user khác không bị lỗi "dubious ownership".

---

## 12. Sự cố thường gặp

| Triệu chứng | Nguyên nhân | Sửa |
|---|---|---|
| Hook không chạy | File không có quyền chạy / `core.hooksPath` trỏ chỗ khác | `chmod +x`, `git config --get core.hooksPath` |
| Hook chặn vì secret ở file bạn không sửa | Thiếu `--branch HEAD` → quét cả branch khác/stash | Thêm `--branch HEAD` (§2) |
| Hook không thấy key vừa sửa | Chưa `git add` | `git add` trước khi commit |
| Action: `BASE and HEAD commits are the same` | Checkout nông / không có commit mới | `fetch-depth: 0`; push không có commit mới thì bình thường |
| Action lỗi trên `macos-latest`/`windows-latest` | Action cần Docker | `runs-on: ubuntu-latest` |
| CI đỏ vì key test (`sk_test_…`, key giả) | Đang chặn cả unverified | `--results=verified,unknown` |
| "Đã rotate rồi" mà vẫn báo **verified** | Rotate chưa có hiệu lực (tạo key mới nhưng chưa xoá/thu hồi key cũ) | Vào dashboard nhà cung cấp thu hồi đúng key cũ, chạy lại |
| Báo **unknown** liên tục cho cùng 1 key | API nhà cung cấp lỗi / runner bị chặn mạng ra ngoài | Đọc `VerificationError`; kiểm tay; xác nhận đã chết mới bỏ qua |
| Kết quả mỗi lần chạy khác nhau | Không pin version, binary tự cập nhật | Pin tag/SHA + `--no-update` |
