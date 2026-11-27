# /observability — Metrics · Logs · Traces · SLO (stack-agnostic)

> *"You can't fix what you can't see. Measure user pain, not server vanity."*

**Trigger**: User wants to add observability/monitoring to any project (web, API, mobile backend, batch, microservices) — independent of language or infrastructure.

**Different from [`monitoring.md`](monitoring.md)**: that file is a concrete setup (Prometheus + Grafana + Telegram on a Docker VPS, Go/Gin). This file is the **thinking layer + standards**: 3 pillars, RED/USE, SLI/SLO/error-budget, multi-window burn alert, distributed tracing, structured logging — choose, then map down to `monitoring.md` to execute.

---

## 0 — Ask before you build (Discovery)

| # | Question | Impact |
|---|---------|-----------|
| Q1 | Backend stack? (Go/Node/Python/Java/...) | Choose client lib + middleware snippet |
| Q2 | Runtime? (Docker Compose / K8s / serverless / bare metal) | Scrape config: static vs service discovery |
| Q3 | Which pillar do you need? (metrics / logs / traces — choose ≥1) | Scopes the work. Metrics are almost always mandatory |
| Q4 | Do you already have Prometheus/Grafana? | Yes → just add `/metrics` + dashboard. No → use `monitoring.md` to build the stack |
| Q5 | SLO target? (e.g. 99.9% availability, p95 < 500ms) | Decides error budget + burn-rate alert |
| Q6 | Where do alerts go? (Telegram / Slack / PagerDuty / email) | Configure the receiver |

> Do not guess. Q1 + Q2 wrong → every snippet is wrong.

---

## 1 — The three pillars (3 Pillars)

```
            ┌──────────── OBSERVABILITY ────────────┐
   METRICS              LOGS                 TRACES
   (what is wrong)   (why it is wrong)   (where in the chain it broke)
   numbers, cheap    text, context       span, cross-service
   alert
   Prometheus        Loki/ELK            Jaeger/Tempo (OTel)
```

| Pillar | Answers the question | Cost | Start from |
|--------|-----------------|------|------------|
| **Metrics** | "Is there a problem? How bad?" | Cheapest | Always do first |
| **Logs** | "What happened?" | Medium | When you need detailed debugging |
| **Traces** | "Which service is slow/failing?" | Expensive (sampling) | When ≥3 services call each other |

**Rollout order**: Metrics → structured Logs → Traces. Do not do traces before you have metrics.

---

## 2 — What to measure: RED + USE

**RED Method — for a service (request-driven):**
- **R**ate — requests/second
- **E**rrors — error rate (5xx / total)
- **D**uration — latency p50/p95/p99

**USE Method — for a resource (CPU/RAM/disk/queue):**
- **U**tilization — % of time busy
- **S**aturation — queue length / wait time
- **E**rrors — error count

> Google's Golden Signals = RED + Saturation. For every new service: make sure you have all 4 metrics (rate, error, latency, saturation) before shipping.

---

## 3 — Instrument `/metrics` (choose per Q1)

Every service exposes a `/metrics` endpoint (Prometheus text format). 3 minimum metrics:
`http_requests_total` (counter), `http_request_duration_seconds` (histogram), `*_in_flight` (gauge).

**Go (Gin)** → already provided in [`monitoring.md`](monitoring.md) Step 1. Reuse it.

**Node (Express + prom-client):**
```js
import { Counter, Histogram, Gauge, register } from 'prom-client'
import 'prom-client/lib/defaultMetrics' // process/runtime metrics

const reqTotal = new Counter({ name: 'http_requests_total', help: 'Total HTTP requests',
  labelNames: ['method', 'route', 'status_code'] })
const reqDur = new Histogram({ name: 'http_request_duration_seconds', help: 'Request duration',
  labelNames: ['method', 'route'], buckets: [.005,.01,.025,.05,.1,.25,.5,1,2.5,5,10] })
const inFlight = new Gauge({ name: 'http_requests_in_flight', help: 'In-flight requests' })

export function metricsMiddleware(req, res, next) {
  if (req.path === '/metrics') return next()
  const end = reqDur.startTimer({ method: req.method })
  inFlight.inc()
  res.on('finish', () => {
    const route = req.route?.path || 'unknown'
    inFlight.dec()
    reqTotal.inc({ method: req.method, route, status_code: res.statusCode })
    end({ route })
  })
  next()
}
// app.use(metricsMiddleware)
// app.get('/metrics', async (_, res) => res.type(register.contentType).send(await register.metrics()))
```

**Python (FastAPI + prometheus_client):**
```python
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from starlette.responses import Response
import time

REQ = Counter('http_requests_total', 'Total requests', ['method','route','status_code'])
DUR = Histogram('http_request_duration_seconds', 'Duration', ['method','route'],
                buckets=(.005,.01,.025,.05,.1,.25,.5,1,2.5,5,10))
INFLIGHT = Gauge('http_requests_in_flight', 'In-flight')

@app.middleware("http")
async def metrics_mw(request, call_next):
    if request.url.path == "/metrics":
        return await call_next(request)
    INFLIGHT.inc(); start = time.perf_counter()
    resp = await call_next(request)
    route = request.scope.get("route").path if request.scope.get("route") else "unknown"
    INFLIGHT.dec()
    REQ.labels(request.method, route, resp.status_code).inc()
    DUR.labels(request.method, route).observe(time.perf_counter() - start)
    return resp

@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
```

**Rules common to every language:**
1. Name as `prefix_name_unit` — e.g. `http_request_duration_seconds`, NOT `requestTimeMs`.
2. Histogram for latency (to compute quantiles server-side), NOT gauge.
3. Low cardinality: do NOT put `user_id`, `request_id`, raw path (`/user/123`) into a label → memory explosion. Use a route template (`/user/:id`).
4. `/metrics` must be blocked from the Internet (nginx `deny all` — see `monitoring.md` Step 5).

---

## 4 — SLI → SLO → Error Budget

```
SLA  (contract with the customer — has a penalty)
 └─ SLO  (internal target, e.g. 99.9%)
     └─ SLI  (actual measurement, e.g. current success_rate)
```

**Common SLIs (PromQL, use a long 28d/30d window):**
```promql
# Availability SLI = good / total
sum(rate(http_requests_total{status!~"5.."}[28d])) / sum(rate(http_requests_total[28d]))

# Latency SLI = % of requests faster than 500ms
sum(rate(http_request_duration_seconds_bucket{le="0.5"}[28d]))
/ sum(rate(http_request_duration_seconds_count[28d]))
```

**SLO → allowed downtime table:**

| SLO % | Downtime/month | Downtime/year | Used for |
|-------|----------------|--------------|----------|
| 99%    | 7.2 hours  | 3.65 days | batch, internal tool |
| 99.9%  | 43.2 min   | 8.76 hours | typical API, web app |
| 99.95% | 21.6 min   | 4.38 hours | core business |
| 99.99% | 4.32 min   | 52.6 min  | payment, auth |

**Error Budget = 1 − SLO.** SLO 99.9% → budget 0.1% = 43.2 min/month of allowed errors.

**Error Budget Policy (tied into the release process):**

| Remaining budget | Action |
|----------------|-----------|
| 100–50% | Ship normally, full speed |
| 50–10%  | Postpone high-risk changes, review carefully |
| 10–0%   | Freeze non-critical features, prioritize fixes |
| ≤ 0%    | Full feature freeze, reliability work only |

> Service tiers: critical 99.95% / essential 99.9% / standard 99.5% / best-effort 99%. Do not set 99.99% for everything — each extra "9" multiplies the cost.

---

## 5 — Alert: Multi-Window Multi-Burn-Rate (Google SRE standard)

Do not alert on "error > 5%". Alert on the **budget burn rate** — catch big incidents fast, ignore small noise.

**Recording rules (compute the burn rate across multiple windows):**
```yaml
groups:
  - name: slo_burn
    interval: 30s
    rules:
      - record: slo:burn_rate_5m
        expr: (1 - (sum(rate(http_requests_total{status!~"5.."}[5m])) / sum(rate(http_requests_total[5m])))) / (1 - 0.999)
      - record: slo:burn_rate_1h
        expr: (1 - (sum(rate(http_requests_total{status!~"5.."}[1h])) / sum(rate(http_requests_total[1h])))) / (1 - 0.999)
      - record: slo:burn_rate_30m
        expr: (1 - (sum(rate(http_requests_total{status!~"5.."}[30m])) / sum(rate(http_requests_total[30m])))) / (1 - 0.999)
      - record: slo:burn_rate_6h
        expr: (1 - (sum(rate(http_requests_total{status!~"5.."}[6h])) / sum(rate(http_requests_total[6h])))) / (1 - 0.999)
```

**Alert rules (2 windows AND'd together to suppress false positives):**
```yaml
groups:
  - name: slo_alerts
    rules:
      # Fast burn — burns 2% of budget in 1h → PAGE immediately
      - alert: ErrorBudgetFastBurn
        expr: slo:burn_rate_1h > 14.4 and slo:burn_rate_5m > 14.4
        for: 2m
        labels: { severity: critical }
        annotations:
          summary: "Burning error budget 14.4x — major incident"
          runbook: "https://runbooks.example.com/fast-burn"

      # Slow burn — burns 5–10% of budget in 6h → TICKET
      - alert: ErrorBudgetSlowBurn
        expr: slo:burn_rate_6h > 6 and slo:burn_rate_30m > 6
        for: 15m
        labels: { severity: warning }
        annotations:
          summary: "Burning error budget 6x — slow leak"

      - alert: ErrorBudgetExhausted
        expr: (slo:burn_rate_1h) < 0   # replace with error_budget_remaining < 0 if available
        for: 5m
        labels: { severity: critical }
```

| Type | Burn rate | Window | Budget burned | Action |
|------|-----------|--------|------------|-----------|
| Fast | 14.4x | 1h + 5m | 2% in 1h | Page (call a person) |
| Slow | 6x | 6h + 30m | 5% in 6h | Ticket |

> Every critical alert MUST have a `runbook` link. An alert without a runbook = waking someone at 3 AM with no idea what to do.

---

## 6 — Structured Logging (Pillar 2)

Log one-line JSON with a `trace_id` to link to traces. Do NOT log `printf` plain text.

```python
# Minimal JSON log — maps similarly across every language
{
  "@timestamp": "2026-06-17T10:30:00Z",
  "level": "ERROR",
  "service": "api", "version": "1.3.0", "env": "production",
  "message": "payment failed",
  "trace_id": "4bf92f3577b34da6...",   # links to Jaeger/Tempo
  "user_id_hash": "ab12...",            # hash, NOT plaintext PII
  "error": { "type": "TimeoutError", "stack": "..." }
}
```

**Rules:**
1. Correct log level: `debug` (dev) / `info` (prod) / `warn` / `error`. Do NOT enable debug in prod.
2. Every error log includes `trace_id` + `error.type` + `stack`.
3. Do NOT log raw secret/password/token/PII → hash or redact.
4. Aggregation: Loki (lightweight, fits Grafana) or ELK (powerful, heavy). Small dev → Loki.
5. Rate-limit log spam (1 error repeated 10k times/min → sample, do not write them all).

---

## 7 — Distributed Tracing (Pillar 3 — only when ≥3 services)

Use **OpenTelemetry** (vendor-neutral standard) → export to Jaeger or Tempo.

```js
// OTel Node — auto-instrument, export Jaeger
import { NodeSDK } from '@opentelemetry/sdk-node'
import { getNodeAutoInstrumentations } from '@opentelemetry/auto-instrumentations-node'
import { OTLPTraceExporter } from '@opentelemetry/exporter-trace-otlp-http'

const sdk = new NodeSDK({
  serviceName: 'api',
  traceExporter: new OTLPTraceExporter({ url: process.env.OTEL_ENDPOINT }),
  instrumentations: [getNodeAutoInstrumentations()],
})
sdk.start()
```

**Rules:**
1. **Sampling 1–10%** in prod — 100% tracing = cost + overhead explosion.
2. **Propagate context** across EVERY service boundary (HTTP header `traceparent`). Missing 1 hop → broken trace.
3. Tag span: `user_id`, `request_id`, `db.query` (sanitized). Do NOT tag secret values.
4. Trace overhead must be < 1% CPU. Measure before enabling everywhere.
5. Link log ↔ trace via `trace_id` (Section 6) → click from Grafana to Jaeger.

---

## 8 — Dashboard (Grafana)

Layer the information: **big number (stat) → trend (time series) → detail (table/heatmap)**.

| Dashboard | Main panel | Grafana ID (import) |
|-----------|-------------|---------------------|
| Node/Host | CPU, RAM, disk, network | 1860 (Node Exporter Full) |
| API (RED) | rate, error %, p50/p95/p99 latency | custom (see `monitoring.md`) |
| PostgreSQL | QPS, connections, replication lag | 9628 |
| Redis | hit rate, evictions, memory | 11835 |
| SLO | compliance %, budget remaining gauge, burn-rate trend | custom |

> Use template variables `${datasource}` + `$service` so one dashboard runs across multiple environments (dev/prod). See `monitoring.md` Step 4 for the add-variable script.

---

## 9 — Pre-ship checklist

```
Metrics
- [ ] /metrics returns http_requests_total + _duration_seconds + _in_flight
- [ ] /metrics blocked from the Internet (nginx deny all → 403)
- [ ] Low label cardinality (NO user_id/raw-path in labels)
- [ ] Prometheus sees the target UP

SLO
- [ ] SLO target agreed with the owner (e.g. 99.9% / p95 500ms)
- [ ] burn_rate recording rules (5m/30m/1h/6h) running
- [ ] Multi-window burn alert: fast (page) + slow (ticket)
- [ ] Every critical alert has a runbook link
- [ ] Error budget policy tied into the release process

Logs (if chosen)
- [ ] Structured JSON logs, with trace_id
- [ ] Prod log level = info, NO PII/secret

Traces (if ≥3 services)
- [ ] OTel context propagates across every hop
- [ ] Sampling 1–10% in prod
- [ ] trace_id links log ↔ Jaeger

Dashboard + Alert
- [ ] RED dashboard for each service
- [ ] SLO dashboard (compliance + budget + burn)
- [ ] Alerts reach the right channel (real test message)
- [ ] Prod thresholds stricter than dev
```

---

## Anti-patterns ❌

- Measuring CPU/RAM (vanity) but NOT error rate + latency (user pain) → blind to real incidents.
- Putting `user_id`/`request_id`/raw path into a Prometheus label → cardinality explosion, OOM.
- Alerting "CPU > 80%" instead of alerting on SLO burn rate → noise, alert fatigue, false pages.
- Critical alert without a runbook → the on-call person does not know how to respond.
- Enabling 100% tracing sampling in prod → cost + overhead explosion.
- Broken context propagation between services → broken, useless trace.
- Gauge for latency instead of histogram → cannot compute p95/p99 server-side.
- Plain text logs without trace_id → cannot link metrics ↔ logs ↔ traces.
- Setting SLO 99.99% for every service "to be safe" → absurdly expensive, no one can meet it.
- Doing traces/logs before having basic metrics → wrong order, wasteful.
- Exposing the Grafana/Prometheus UI to the Internet without auth → leaks all internal metrics.

---

## When to run /observability

- Before opening public traffic / running a large ad campaign.
- When a 3rd service starts calling others (traces needed).
- When there is an incident and "no one knows why it's slow".
- When you want to sign an SLA with a customer → you need SLO + error budget first.
- Afterward: use [`monitoring.md`](monitoring.md) to build the concrete Prometheus + Grafana + Telegram stack.
