# /monitoring — Prometheus + Grafana Monitoring Playbook

> Activate: khi user muốn thêm monitoring stack vào một project Go.
> Stack: Prometheus + Grafana + Node Exporter + PostgreSQL/Redis exporters + Telegram alerting.

---

## When to Trigger

- User nói: "thêm monitoring", "setup Prometheus", "setup Grafana", "theo dõi server", "alert khi server down"
- Task liên quan: metrics API, dashboard, alerting, performance tracking

---

## Architecture Decision (hỏi trước khi build)

```
Option A — Full stack on dev VPS:
  Prometheus + Grafana + exporters → cùng docker-compose với app
  Access: http://<vps-ip>:3000
  Use when: dev/staging environment

Option B — Split (Grafana central):
  Prod VPS: Prometheus + exporters (internal only)
            Nginx /prom-proxy/ → Prometheus (basic auth htpasswd)
  Dev VPS:  Grafana → query Prod qua https://<domain>/prom-proxy/
  Use when: 1 Grafana quản lý nhiều môi trường (dev + prod)

Option C — Full stack on prod (Grafana on prod):
  Prod VPS: Prometheus + Grafana + exporters
            Nginx subdomain HTTPS → Grafana
            Access: https://grafana.<domain>
  Use when: prod tự quản lý, không phụ thuộc dev VPS, Cloudflare protected
```

Questions để hỏi user (nếu chưa rõ):

```
1. Option nào? (A / B / C)
2. App viết bằng gì? (Go/Node/Python — ảnh hưởng metrics middleware)
3. DB: PostgreSQL? Redis? (chọn exporter phù hợp)
4. Có Telegram bot chưa? (cần bot token + chat ID cho alerting)
5. Prefix container name? (VD: myapp-, shop-, edu-)
6. Dùng **phiên bản mới nhất** của Prometheus/Grafana/exporter hay pin version trong skill?
   (mặc định pin bản đã test ở dưới; muốn mới nhất thì xem "Phiên bản" bên dưới trước khi dùng)
7. Có muốn **tích hợp AI assistant** không? (vd Grafana LLM app, hoặc dịch vụ tóm tắt/giải thích
   alert bằng LLM) — nếu có thì phải hỏi user AI API key (xem "Tích hợp AI" bên dưới)
```

### Phiên bản — hỏi trước khi pin hay lấy mới nhất

Skill pin sẵn bản đã test production (vd `prom/prometheus:v2.51.0`, `grafana/grafana:10.4.2`,
`prom/node-exporter:v1.7.0`). **Hỏi user muốn gì:**

- **Pin version (mặc định, khuyến nghị prod):** giữ nguyên tag trong skill — build lặp lại được, không
  vỡ do upstream đổi. Trước khi dùng, kiểm tra có bản vá bảo mật mới hơn không rồi chốt với user.
- **Mới nhất:** tra tag ổn định mới nhất (GitHub releases / Docker Hub) cho từng image, **thay tag cụ
  thể** — KHÔNG dùng `:latest` trần (mất khả năng reproduce + dễ vỡ Grafana dashboard schema khi lên
  major mới). Lên major (vd Grafana 10 → 11) phải kiểm dashboard còn tương thích không.

### Tích hợp AI — chỉ khi user muốn + luôn hỏi API key

Nếu user trả lời câu 7 là có, hỏi rõ **tích hợp kiểu nào** rồi mới làm:

| Kiểu | Cần hỏi user |
|---|---|
| **Grafana LLM app** (hỏi-đáp/giải thích panel ngay trong Grafana) | Provider (OpenAI/Anthropic/…) + **AI API key** |
| **Tóm tắt/giải thích alert bằng LLM** (gắn vào contact point / webhook) | Provider + **AI API key** + endpoint nhận |

Quy tắc bắt buộc:
- **Luôn hỏi user cung cấp AI API key** — không tự bịa, không hardcode. Đưa vào `.env` /
  secret (vd `AI_API_KEY=`), **không commit** vào git (cùng nhóm với `GRAFANA_PASSWORD`).
- User **không** muốn AI → bỏ qua hoàn toàn, monitoring vẫn chạy đủ (AI là tùy chọn, không phải lõi).
- Không gửi metric/log chứa PII ra API AI bên ngoài khi chưa được user đồng ý.

---

## Step 1 — Backend: Expose `/metrics`

**Go + Gin — install:**
```bash
go get github.com/prometheus/client_golang@latest
```

**`internal/middlewares/prometheusMetrics.go`:**
```go
package middlewares

import (
    "strconv"
    "strings"
    "time"
    "github.com/gin-gonic/gin"
    "github.com/prometheus/client_golang/prometheus"
    "github.com/prometheus/client_golang/prometheus/promauto"
)

var (
    httpRequestsTotal = promauto.NewCounterVec(prometheus.CounterOpts{
        Name: "http_requests_total", Help: "Total HTTP requests",
    }, []string{"method", "path", "status_code"})

    httpRequestDuration = promauto.NewHistogramVec(prometheus.HistogramOpts{
        Name:    "http_request_duration_seconds", Help: "HTTP request latency",
        Buckets: []float64{.005, .01, .025, .05, .1, .25, .5, 1, 2.5, 5, 10},
    }, []string{"method", "path"})

    httpRequestsInFlight = promauto.NewGauge(prometheus.GaugeOpts{
        Name: "http_requests_in_flight", Help: "Current in-flight requests",
    })
)

func normalizePath(path string) string {
    if path == "" { return "unknown" }
    return strings.TrimPrefix(path, "/api")
}

func PrometheusMetrics() gin.HandlerFunc {
    return func(c *gin.Context) {
        if c.Request.URL.Path == "/metrics" { c.Next(); return }
        path := normalizePath(c.FullPath())   // c.FullPath() = pattern, not UUID
        start := time.Now()
        httpRequestsInFlight.Inc()
        c.Next()
        httpRequestsInFlight.Dec()
        httpRequestsTotal.WithLabelValues(c.Request.Method, path, strconv.Itoa(c.Writer.Status())).Inc()
        httpRequestDuration.WithLabelValues(c.Request.Method, path).Observe(time.Since(start).Seconds())
    }
}
```

**`internal/routers/router.go`:**
```go
import "github.com/prometheus/client_golang/prometheus/promhttp"

r.Use(middlewares.PrometheusMetrics())
r.GET("/metrics", gin.WrapH(promhttp.Handler()))
```

**Optional — custom cache metrics `internal/metrics/cache.go`:**
```go
package metrics

import (
    "github.com/prometheus/client_golang/prometheus"
    "github.com/prometheus/client_golang/prometheus/promauto"
)

var (
    CacheHits = promauto.NewCounterVec(prometheus.CounterOpts{
        Name: "app_cache_hits_total",
    }, []string{"feature"})

    CacheMisses = promauto.NewCounterVec(prometheus.CounterOpts{
        Name: "app_cache_misses_total",
    }, []string{"feature"})
)
```

Wire vào service:
```go
metrics.CacheHits.WithLabelValues("jwt_blacklist").Inc()   // hit
metrics.CacheMisses.WithLabelValues("jwt_blacklist").Inc() // miss
```

---

## Step 2 — Docker Compose

**`docker-compose.yml` (dev / Option A):**
```yaml
  prometheus:
    image: prom/prometheus:v2.51.0
    container_name: <app>-prometheus
    volumes:
      - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml:ro
      - /opt/<app>/monitoring/prometheus:/prometheus      # host-path, not named volume
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
      - '--storage.tsdb.retention.time=15d'
      - '--web.enable-lifecycle'
    networks: [<app>-net]
    restart: unless-stopped

  grafana:
    image: grafana/grafana:10.4.2
    container_name: <app>-grafana
    volumes:
      - /opt/<app>/monitoring/grafana:/var/lib/grafana    # host-path
      - ./monitoring/grafana/provisioning:/etc/grafana/provisioning:ro
    environment:
      GF_SECURITY_ADMIN_USER: admin
      GF_SECURITY_ADMIN_PASSWORD: ${GRAFANA_PASSWORD}
      GF_SERVER_ROOT_URL: http://<vps-ip>:3000
      GF_USERS_ALLOW_SIGN_UP: "false"
      GF_AUTH_ANONYMOUS_ENABLED: "false"
    ports: ["${GRAFANA_PORT:-3000}:3000"]
    networks: [<app>-net]
    restart: unless-stopped
    depends_on: [prometheus]

  node_exporter:
    image: prom/node-exporter:v1.7.0
    container_name: <app>-node-exporter
    pid: host
    volumes:
      - /proc:/host/proc:ro
      - /sys:/host/sys:ro
      - /:/rootfs:ro
    command:
      - '--path.procfs=/host/proc'
      - '--path.sysfs=/host/sys'
      - '--collector.filesystem.mount-points-exclude=^/(sys|proc|dev|host|etc)($$|/)'
    networks: [<app>-net]
    restart: unless-stopped

  postgres_exporter:           # xóa nếu app không dùng PostgreSQL
    image: prometheuscommunity/postgres-exporter:v0.15.0
    container_name: <app>-postgres-exporter
    environment:
      DATA_SOURCE_NAME: postgresql://${DB_USER}:${DB_PASSWORD}@db:5432/${DB_NAME}?sslmode=disable
    networks: [<app>-net]
    restart: unless-stopped
    depends_on: [db]

  redis_exporter:              # xóa nếu app không dùng Redis
    image: oliver006/redis_exporter:v1.58.0
    container_name: <app>-redis-exporter
    environment:
      REDIS_ADDR: redis://redis:6379
    networks: [<app>-net]
    restart: unless-stopped
    depends_on: [redis]
```

**`docker-compose.prod.yml` — Option B (no Grafana, add prom_auth):**
```yaml
  nginx:
    volumes:
      - ./nginx/nginx.prod.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/ssl:/etc/nginx/ssl:ro
      - ./nginx/prom_auth:/etc/nginx/prom_auth:ro    # ← thêm dòng này

  prometheus:
    volumes:
      - ./monitoring/prometheus.prod.yml:/etc/prometheus/prometheus.yml:ro
      - /opt/<app>/monitoring/prometheus:/prometheus
  # node_exporter, postgres_exporter, redis_exporter — copy từ dev, không đổi
  # KHÔNG có grafana service
```

**`docker-compose.prod.yml` — Option C (Grafana on prod, no port exposed):**
```yaml
  grafana:
    image: grafana/grafana:10.4.2
    container_name: <app>-grafana
    volumes:
      - /opt/<app>/monitoring/grafana:/var/lib/grafana
      - ./monitoring/grafana/provisioning:/etc/grafana/provisioning:ro
    environment:
      GF_SECURITY_ADMIN_USER: admin
      GF_SECURITY_ADMIN_PASSWORD: ${GRAFANA_PASSWORD}
      GF_SERVER_ROOT_URL: https://grafana.<domain>
      GF_SERVER_DOMAIN: grafana.<domain>
      GF_USERS_ALLOW_SIGN_UP: "false"
      GF_AUTH_ANONYMOUS_ENABLED: "false"
      GF_SECURITY_COOKIE_SECURE: "true"
      GF_SECURITY_COOKIE_SAMESITE: "lax"
    networks: [<app>-net]
    restart: unless-stopped
    depends_on: [prometheus]
    # Không expose port — Nginx proxy vào
```

---

## Step 3 — Prometheus Config

**`monitoring/prometheus.yml`:**
```yaml
global:
  scrape_interval: 15s
  evaluation_interval: 15s

scrape_configs:
  - job_name: <app>_api
    static_configs:
      - targets: ['api:8080']       # tên service trong docker-compose
    metrics_path: /metrics

  - job_name: node
    static_configs:
      - targets: ['node_exporter:9100']

  - job_name: postgres               # xóa nếu không dùng PostgreSQL
    static_configs:
      - targets: ['postgres_exporter:9187']

  - job_name: redis                  # xóa nếu không dùng Redis
    static_configs:
      - targets: ['redis_exporter:9121']

  - job_name: prometheus
    static_configs:
      - targets: ['localhost:9090']
```

---

## Step 4 — Grafana Provisioning

**`monitoring/grafana/provisioning/datasources/prometheus.yml`:**
```yaml
apiVersion: 1
datasources:
  - name: Prometheus
    type: prometheus
    access: proxy
    url: http://prometheus:9090
    isDefault: true
    editable: false
```

**`monitoring/grafana/provisioning/dashboards/dashboards.yml`:**
```yaml
apiVersion: 1
providers:
  - name: <App>
    orgId: 1
    folder: ''
    type: file
    disableDeletion: false
    updateIntervalSeconds: 30
    options:
      path: /etc/grafana/provisioning/dashboards
```

**Dashboard JSONs:**

| Dashboard | Source | Notes |
|---|---|---|
| Node Exporter Full | `curl -sL "https://grafana.com/api/dashboards/1860/revisions/latest/download" -o node-exporter.json` | ID 1860 |
| PostgreSQL | `curl -sL "https://grafana.com/api/dashboards/9628/revisions/latest/download" -o postgres.json` | ID 9628 |
| Redis | Viết custom từ đầu | Community dashboard ID 763 không tương thích Grafana 10.4 |
| Go API | Viết custom từ đầu | Cần metric names khớp với middleware |

**Script thêm `${datasource}` variable vào mọi dashboard (multi-env support):**
```python
import json, re, glob

for path in glob.glob("monitoring/grafana/provisioning/dashboards/*.json"):
    with open(path) as f: d = json.load(f)
    t = d.setdefault("templating", {"list": []})
    t["list"] = [v for v in t.get("list", []) if v.get("name") != "datasource"]
    t["list"].insert(0, {
        "name": "datasource", "type": "datasource",
        "pluginId": "prometheus", "label": "🌍 Environment",
        "query": "prometheus", "refresh": 1,
        "includeAll": False, "multi": False,
        "options": [], "current": {}, "hide": 0, "skipUrlSync": False
    })
    content = re.sub(r'"uid":\s*"[A-Z0-9a-z_\-]{8,}"', '"uid": "${datasource}"', json.dumps(d))
    with open(path, 'w') as f: f.write(content)
    print(f"Updated: {path}")
```

> **Chú ý:** Community dashboards dùng `${DS_PROMETHEUS}` — script trên không bắt được pattern này.
> Chạy sau: `sed -i 's/"uid": "\${DS_PROMETHEUS}"/"uid": "\${datasource}"/g' *.json`

---

## Step 5 — Nginx Config

**Dev/Option A — block `/metrics` + Grafana subdomain:**
```nginx
# Trong server block chính
location = /metrics {
    deny all;
    return 403;
}

# Server block riêng cho Grafana subdomain
server {
    listen 80;
    server_name <app>-grafana.<domain>;
    location / {
        proxy_pass http://grafana:3000;
        proxy_set_header Host $host;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

**Option B — Prod: Prometheus auth proxy:**
```nginx
location = /metrics { deny all; return 403; }

location /prom-proxy/ {
    auth_basic           "Prometheus";
    auth_basic_user_file /etc/nginx/prom_auth;
    rewrite ^/prom-proxy/(.*)$ /$1 break;
    set $upstream_prom prometheus:9090;
    proxy_pass http://$upstream_prom;
    proxy_set_header Host $host;
}
```

```bash
apt-get install -y apache2-utils
htpasswd -cb nginx/prom_auth prom_user <strong-password>
# File này không được commit vào git
```

**Option C — Prod: Grafana subdomain HTTPS:**
```nginx
server {
    listen 443 ssl;
    server_name grafana.<domain>;
    ssl_certificate     /etc/nginx/ssl/fullchain.pem;
    ssl_certificate_key /etc/nginx/ssl/privkey.pem;

    location = /metrics { deny all; return 403; }

    location / {
        proxy_pass http://grafana:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
server {
    listen 80;
    server_name grafana.<domain>;
    return 301 https://$host$request_uri;
}
```

> Cloudflare: A record `grafana.<domain>` → Prod VPS IP, Proxied ON, SSL/TLS = Full (Strict).

---

## Step 6 — Prod Prometheus Datasource (Option B only)

Option C bỏ qua bước này — Grafana đọc thẳng `http://prometheus:9090` qua docker network.

```bash
curl -u admin:${GRAFANA_PASSWORD} -X POST http://<dev-vps>:3000/api/datasources \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Prod Prometheus",
    "type": "prometheus",
    "access": "proxy",
    "url": "https://<domain>/prom-proxy/",
    "basicAuth": true,
    "basicAuthUser": "prom_user",
    "secureJsonData": {"basicAuthPassword": "<prom_password>"},
    "isDefault": false
  }'
```

---

## Step 7 — Host-path Directories

```bash
# Dev VPS (Option A hoặc B)
mkdir -p /opt/<app>/monitoring/prometheus /opt/<app>/monitoring/grafana
chown -R 65534:65534 /opt/<app>/monitoring/prometheus   # nobody (prometheus)
chown -R 472:472 /opt/<app>/monitoring/grafana           # grafana user

# Prod VPS — Option B (không cần grafana dir)
mkdir -p /opt/<app>/monitoring/prometheus
chown -R 65534:65534 /opt/<app>/monitoring/prometheus

# Prod VPS — Option C (cần cả hai)
mkdir -p /opt/<app>/monitoring/prometheus /opt/<app>/monitoring/grafana
chown -R 65534:65534 /opt/<app>/monitoring/prometheus
chown -R 472:472 /opt/<app>/monitoring/grafana
```

---

## Step 8 — Telegram Alerting

**Tạo bot:**
1. Chat với @BotFather → `/newbot` → lưu token
2. Send `/start` cho bot → gọi `https://api.telegram.org/bot<token>/getUpdates` → lấy `chat.id`
3. Dùng bot riêng cho dev và prod (tránh noise)

**Tạo contact point:**
```bash
curl -u admin:${GRAFANA_PASSWORD} -X POST http://<grafana>:3000/api/v1/provisioning/contact-points \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Telegram — <App> Alerts",
    "type": "telegram",
    "settings": {
      "bottoken": "<bot_token>",
      "chatid": "<chat_id>",
      "message": "{{ if eq .Status \"firing\" }}🚨{{ else }}✅{{ end }} [{{ .Status | toUpper }}] {{ .CommonLabels.alertname }}\n\n{{ range .Alerts }}📌 {{ .Annotations.summary }}\n{{ .Annotations.description }}\n{{ end }}"
    },
    "disableResolveMessage": false
  }'
```

**6 alert rules cần có:**

| Alert | Condition | Dev | Prod |
|---|---|---|---|
| API High Error Rate | 5xx / total > X% | 5%, for 5m | 2%, for 3m |
| RAM Critical | RAM used > X% | 90%, for 2m | 85%, for 2m |
| Disk Critical | disk / > 90% | 90%, for 1m | 90%, for 1m |
| CPU Critical | CPU > 90% | 90%, for 2m | 90%, for 2m |
| Redis Eviction | evicted_keys rate > 0 | for 1m | for 1m |
| RAM Warning | RAM used > X% | 80%, for 5m | 75%, for 5m |

---

## Step 9 — UFW / Firewall

```bash
# Dev — allow Grafana port
ufw-docker allow <app>-grafana 3000

# Dev — allow port 80 cho subdomain routing
ufw route allow proto tcp to any port 80

# Prod Option B/C — Prometheus chỉ internal, không expose port
# Grafana (Option C) đi qua nginx port 443 — không cần ufw-docker riêng
```

> **Lesson learned:** `ufw allow 80` mở INPUT chain, không đủ cho Docker containers.
> Cần `ufw route allow` (FORWARD chain) hoặc `ufw-docker allow <container> <port>`.

---

## Adapter Rules — Những gì PHẢI đổi khi clone

| Item | Đổi sang |
|---|---|
| Container prefix | `<app>-` |
| Docker network | `<app>-net` |
| Host-path base | `/opt/<app>/monitoring/` |
| Prometheus job name | `<app>_api` |
| Grafana ROOT_URL | URL của VPS mới |
| Grafana subdomain | `<app>-grafana.<domain>` |
| prom_auth password | tạo password mới |
| Telegram bot token | tạo bot mới riêng cho app |
| Dashboard UIDs | đổi UID để tránh conflict nếu cùng Grafana |

## Những gì KHÔNG cần đổi

- Middleware Go code (generic — không có gì app-specific)
- Prometheus scrape config format
- Grafana provisioning YAML format
- Alert rule PromQL expressions
- Telegram message template
- Dashboard JSON structure (chỉ đổi UID và title)
- Host-path chown commands (user IDs 65534/472 là cố định theo image)

---

## Checklist Clone sang App Mới

```bash
# 1. Backend
cp <ref-backend>/internal/middlewares/prometheusMetrics.go → <app>/internal/middlewares/
cp <ref-backend>/internal/metrics/cache.go                 → <app>/internal/metrics/
# Sửa: package import path

# 2. Infra
cp <ref-infra>/monitoring/prometheus.yml                   → <app>-infra/monitoring/
cp <ref-infra>/monitoring/prometheus.prod.yml              → <app>-infra/monitoring/  (Option B)
cp <ref-infra>/monitoring/grafana/                         → <app>-infra/monitoring/grafana/
# Sửa: job_name, container names, dashboard UIDs + titles

# 3. Docker Compose
# Thêm monitoring services vào docker-compose.yml + docker-compose.prod.yml
# Sửa: container_name prefix, network name, host-path base

# 4. Nginx
# Thêm /metrics block + Grafana server block hoặc /prom-proxy/ location
# Không dùng copy nguyên file — chỉ copy 2 block cần thiết

# 5. Env vars — thêm vào .env.example
GRAFANA_PASSWORD=
GRAFANA_PORT=3000
```

**Verify sau khi deploy:**
```bash
# Prometheus targets UP
curl http://<vps>:9090/api/v1/targets | jq '.data.activeTargets[] | {job: .labels.job, health}'

# Metrics endpoint hoạt động
curl http://<vps>:8080/metrics | grep http_requests_total

# Metrics bị block từ ngoài
curl https://<domain>/metrics    # → phải 403
```

---

## Security Checklist

- [ ] `GRAFANA_PASSWORD` không commit vào git (`.gitignore` hoặc `.env`)
- [ ] `nginx/prom_auth` không commit vào git
- [ ] `/metrics` trả 403 khi hit qua domain (Nginx block)
- [ ] `GF_AUTH_ANONYMOUS_ENABLED=false`
- [ ] Grafana trên prod: `GF_SECURITY_COOKIE_SECURE=true`
- [ ] Prometheus không expose port ra ngoài (chỉ internal docker network)
- [ ] Prod Prometheus chỉ accessible qua `/prom-proxy/` với basic auth (Option B) hoặc Grafana nội bộ (Option C)

---

## Anti-patterns

- Expose Prometheus UI công khai — chỉ dùng `/prom-proxy/` hoặc giữ internal
- Named Docker volumes cho Prometheus/Grafana — bị xóa khi `docker compose down`
- Cùng Telegram bot cho dev + prod — dev noise sẽ át prod alerts
- Hardcode datasource UID trong dashboard JSON — dùng `${datasource}` variable
- Dùng `c.Request.URL.Path` thay vì `c.FullPath()` — gây cardinality explosion với UUIDs
- Community dashboard ID 763 (Redis) với Grafana 10.4 — dùng custom JSON (schemaVersion 38)
- Chạy Grafana trên prod mà không có Nginx + SSL — expose trực tiếp port 3000

