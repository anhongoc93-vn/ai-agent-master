# System Design Patterns — Deep-Dive Library (28 hệ thống)

> Thư viện chưng cất **28 hệ thống thật** — từ nền tảng scaling/estimation tới payment, digital
> wallet, stock exchange. Dùng cùng [[system-design]] (command `/system-design`): sau khi high-level
> design xong, tra đúng pattern ở đây để deep-dive component quan trọng.
> Mỗi mục có: **Requirements · High-level · Data/API · Deep dive (kỹ thuật cốt lõi) · Bottleneck &
> trade-off · Gotcha** (bài học không hiển nhiên).

## Mục lục

| Phần | Hệ thống |
|---|---|
| **A. Nền tảng** (1–3) | Scaling · Back-of-envelope · Framework 4 bước |
| **B. Building blocks** (4–7) | Rate limiter · Consistent hashing · Key-Value store · Unique ID |
| **C. Web & social** (8–13) | URL shortener · Web crawler · Notification · News feed · Chat · Autocomplete |
| **D. Media & geo** (14–18) | YouTube · Google Drive · Proximity · Nearby friends · Google Maps |
| **E. Data infrastructure** (19–24) | Message queue · Metrics/alerting · Ad-click aggregation · Hotel booking · Email · S3 |
| **F. Real-time & tài chính** (25–28) | Leaderboard · Payment · Digital wallet · Stock exchange |

---

## Phần A — Nền tảng (1–3)

### 1. Scaling to Millions of Users
- **Requirements:** functional — read/write with skewed frequency, serve static+dynamic content across geos, async task processing | non-functional — HA/redundancy at every tier, low latency, horizontal scalability, cross-shard consistency, automated deploy+monitoring.
- **High-level:** DNS → load balancer → stateless web tier → cache-aside → master/slave DB (+ shards); CDN at edge for static; message queue for async producers/consumers; multi-DC via GeoDNS.
- **Data / API:** session state externalized to shared datastore (keeps web tier stateless); schema replicated per shard on a distribution key (e.g. user_id); cache entries TTL'd; MQ payload published by producer, drained by consumer.
- **Deep dive:** master-slave replication (all writes → master, reads fan out to replicas); horizontal sharding by shard key; consistent hashing for dynamic resharding; LRU cache eviction; GeoDNS nearest-DC routing with cross-DC sync.
- **Bottleneck & trade-off:** single-server cap → LB + scale-out (↑complexity); DB read load → replicas (↑staleness); uneven shards / celebrities → dedicated shards (↑ops); cross-shard joins → denormalize (↑redundancy).
- **Gotcha:** on master failover the promoted slave may lag → data loss needs recovery scripts; cache↔DB writes aren't in one transaction → no atomicity, desync is inherent (mitigate w/ TTL + invalidation).

### 2. Back-of-the-Envelope Estimation
- **Requirements:** functional — estimate QPS, storage, bandwidth, media, retention | non-functional — 99.9%+ availability, low latency, survive peak spikes.
- **High-level:** reason across cache tiers (L1/L2/main mem), storage tiers (SSD/HDD/distributed DCs), and intra- vs inter-region network.
- **Data / API:** example tweet schema — tweet_id 64B + text 140B + media ~1MB avg; drives both storage and bandwidth math.
- **Deep dive:** powers-of-two capacity scale; latency ladder — L1 0.5ns, main mem 100ns, SSD 150µs, HDD 10ms, inter-region 150ms. QPS = (DAU × actions/user/day) / 86,400 × peak-multiplier (e.g. 150M×2/86.4k ≈ 3.5k avg → ×2 = 7k peak). Storage = DAU × items/day × media_rate × avg_size × 365 × retention_yrs (≈30TB/day → ~55PB over 5yr).
- **Bottleneck & trade-off:** disk I/O orders slower than memory; compression trades CPU for bandwidth; availability tiers — 99% = 3.65d/yr down, 99.99% = 52min/yr.
- **Gotcha:** peak QPS is 2-3× average — never size to the mean; retention compounds storage, so a 5yr window forces petabyte planning; the 150ms inter-DC latency dominates cross-region designs.

### 3. System Design Framework (4 bước)
- **Requirements:** functional — pin down features, platforms (web/mobile), existing-tech constraints | non-functional — performance at scale, latency, online/offline handling, error resilience.
- **High-level:** client → API → cache/CDN → DB; two canonical flows — write path (persist → populate feeds) and read path (aggregate → display); validate the box diagram with back-of-envelope numbers.
- **Data / API:** stage favors documenting assumptions + use cases over granular schema; API/schema detail deferred to deep-dive.
- **Deep dive:** 4-step method — (1) Understand & clarify, 3-10 min (features, scale, platforms); (2) High-level blueprint, 10-15 min (box diagram + validate w/ math); (3) Deep dive, 10-25 min (prioritize the bottleneck component for THIS problem); (4) Wrap-up, 3-5 min (recap, scaling, error handling, 1M→10M evolution).
- **Bottleneck & trade-off:** surface bottlenecks via prioritized component analysis → caching/CDN/DB tuning; pragmatism vs over-engineering; breadth vs depth (cover critical parts, don't rabbit-hole).
- **Gotcha:** going silent gets penalized — narrate continuously; jumping to architecture before clarifying requirements destroys credibility.

---

## Phần B — Building blocks (4–7)

### 4. Rate Limiter
- **Requirements:** functional — server-side throttling w/ multiple configurable rules, throttle notifications, works standalone or in-app | non-functional — minimal latency, low memory, distributed + fault-tolerant, clear 429 exception handling.
- **High-level:** client → middleware/API-gateway → rate limiter → backend; counters in Redis; placement server-side (preferred) or gateway; client-side is unreliable.
- **Data / API:** Redis key `{user_id}:{endpoint}:{window}`; `allowRequest(user,limit,window)→bool`, `incrementCounter(key)`, `getCounter(key)`; TTL = window length; return throttle headers.
- **Deep dive:** (1) Token bucket — `tokens=min(cap, tokens+elapsed×refill_rate)`, allows bursts, memory-cheap; (2) Leaking bucket — FIFO queue drained at fixed `cap/window`, smooth outflow, delays spikes; (3) Fixed window counter — reset per interval, simple but 2× burst at edges; (4) Sliding window log — store timestamps, exact but O(n)/user memory; (5) Sliding window counter — `weighted = curr + prev×overlap_ratio`, cheap approximation.
- **Bottleneck & trade-off:** accuracy vs memory (log exact/heavy, counter approx/light); single Redis fast but SPOF, multi-DC adds sync; burst tolerance (token bucket allows, fixed window blocks).
- **Gotcha:** fixed window can pass 2× limit at boundaries (both adjacent windows accept); sliding-log memory scales with request VOLUME not user count — hot endpoints explode storage; distributed race conditions require atomic Redis Lua scripts, not read-modify-write.

### 5. Consistent Hashing
- **Requirements:** kill the `hash(key) % N` problem where adding/removing a server remaps nearly all keys → cache-miss storm; enable horizontal scaling with minimal data movement.
- **High-level:** hash servers AND keys onto one ring (0 … 2^160-1 via SHA-1); a key belongs to the first server clockwise from it.
- **Deep dive:** adding/removing a node only remaps the keyspace between that node and its predecessor (the anticlockwise arc) → fraction moved ≈ 1/N vs (N-1)/N for modulo. Virtual nodes — each physical server placed at many ring positions → shrinks distribution std-dev, avoids hotspots, and supports heterogeneous capacity (more vnodes for bigger servers). Ring lookup O(log N) with a sorted structure.
- **Bottleneck & trade-off:** more vnodes = smoother distribution but more metadata; SHA-1 uniform but CPU-heavier; data movement minimized, never zero.
- **Gotcha:** affected keyspace runs *backward* (anticlockwise) from the changed node — counterintuitive vs clockwise lookup; balance guarantee only holds if the hash function is genuinely uniform, so vnodes alone don't fix a poor hash.

### 6. Key-Value Store
- **Requirements:** functional — `put(key,value)`/`get(key)`, pairs <10KB, auto-scale, tunable consistency | non-functional — HA, low latency, CAP forces pick-two (CP block-writes vs AP accept-and-reconcile).
- **High-level:** coordinator = client proxy; decentralized nodes on a consistent-hash ring (no SPOF); replicate to N nodes across DCs. Write path: commit log → memtable → SSTable flush. Read path: memtable → bloom filter → SSTable.
- **Data / API:** get/put over ring; replica placement by consistent hashing + vnodes.
- **Deep dive:** Quorum (N,W,R) with `W+R>N` ⇒ strong consistency; R=1/W=N fast reads, W=1/R=N fast writes, N=3 W=R=2 balanced. Vector clocks `[server_id, counter]` — bump writer's counter on each write; X→Y descends if every X counter ≤ Y's (no conflict), else siblings; size grows → needs trimming. Merkle trees — leaves hash data buckets, parents hash children; compare roots, recurse only on mismatched subtrees → O(log N), sync only diverged buckets. Failures: gossip heartbeats detect down nodes; sloppy quorum + hinted handoff for temp outages; Merkle anti-entropy for permanent.
- **Bottleneck & trade-off:** consistency vs availability tuned via W+R vs N; read latency (bloom+SSTable slower than cache); vector-clock growth; partition recovery complexity.
- **Gotcha:** vector clocks only DETECT siblings — resolution is punted to the app; ignore them and you serve stale data. Sloppy quorum violates `W+R>N` during partitions → a stale-read window until hinted handoff completes, so even a "strong" config is eventually-consistent under failure.

### 7. Unique ID Generator (Distributed)
- **Requirements:** functional — 64-bit numeric IDs, time-sortable, ≥10K IDs/sec | non-functional — no strict +1 sequentiality, cross-datacenter, HA (mission-critical).
- **High-level:** four approaches — (1) multi-master DB auto-increment with per-server step offset, (2) 128-bit UUID (no coordination), (3) centralized ticket server, (4) Snowflake (chosen).
- **Data / API:** stateless generator per node keyed by hardcoded datacenter+machine IDs; no shared store.
- **Deep dive — Snowflake 64-bit layout:** 1 sign bit (0) + 41 timestamp bits (ms since custom epoch) + 5 datacenter bits (32 DCs) + 5 machine bits (32/DC) + 12 sequence bits (4096 IDs/ms/node, resets each ms). Theoretical ~4.3M IDs/sec. Timestamp in high bits ⇒ lexicographic = chronological order. Custom epoch buys ~69 yrs of 41-bit lifespan.
- **Bottleneck & trade-off:** multi-master is simplest but not time-sorted and scales poorly across DCs; UUID drops coordination but breaks the 64-bit + ordering constraints; ticket server is a SPOF/bottleneck. Snowflake trades bit-field tuning complexity for decentralization + monotonicity. Section lengths are tunable (fewer sequence bits ⇒ lower burst but longer epoch life).
- **Gotcha:** clock skew/rollback (NTP correcting *backward*) produces duplicate IDs or inversions — needs NTP + rollback detection/circuit-breaking. DC/machine IDs are topology-coupled, so rescaling means reassigning IDs; 12-bit sequence overflows under single-ms bursts.

---

## Phần C — Web & social (8–13)

### 8. URL Shortener
- **Requirements:** functional — POST shorten, GET redirect, minimal-length unique short URLs | non-functional — 100M writes/day × 10 yr = 365B records (~365 TB), 10:1 read:write, read-optimized.
- **High-level:** `POST /api/v1/data/shorten` → shortURL; `GET /api/v1/{shortUrl}` → 301/302 redirect. Stateless web tier + cache + sharded/replicated DB.
- **Data / API:** table `{id PK, shortURL, longURL}`; index on shortURL; cache layer fronts DB for reads.
- **Deep dive:** two encoding schemes. (a) **Base62** [0-9a-zA-Z] of a distributed unique ID — 7 chars ≈ 3.5T combos, collision-free, deterministic, but needs an ID generator and sequential IDs are predictable/enumerable. (b) **Hash (CRC32/MD5/SHA-1) → first 7 chars** — fixed length, no ID generator, but collisions require resolution (Bloom filter check or recursively append salt & rehash). Write flow: dedup-check existing longURL → generate ID → base62 → store.
- **Bottleneck & trade-off:** read-heavy ⇒ cache is essential; DB scaled via replication + sharding; base62 vs hash is the central decision (collision-free+predictable vs fixed-length+collision-prone).
- **Gotcha:** 301 (permanent) is browser-cached ⇒ fewer server hits but kills click analytics; use 302 (temporary) when you need per-click tracking. Sequential base62 IDs leak volume/business metrics — enumerable security concern.

### 9. Web Crawler
- **Requirements:** functional — fetch HTML, detect new/changed pages, dedup content, 5-yr retention (~30 PB) | non-functional — 1B pages/month (~400 pages/s, 800 QPS peak), scalable, robust (malformed HTML/crashes/malicious links), polite, extensible.
- **High-level:** Seed URLs → URL Frontier → HTML Downloader → DNS Resolver → Content Parser → content-seen dedup → Content Storage; URL Extractor → URL Filter → URL-seen dedup → back into Frontier.
- **Data / API:** disk-based content store (hot data in memory); Bloom filter / hash set for seen-URLs and seen-content hashes; DNS cache.
- **Deep dive:** **BFS** (not DFS — depth can be unbounded). **URL Frontier = two-stage queues**: *front queues* enforce priority (PageRank/update-frequency) via a prioritizer; *back queues* enforce **politeness** — a router maps each hostname to one dedicated FIFO queue owned by a single worker thread that adds inter-request delay ⇒ one in-flight request per host. Queue selector does biased-random pull favoring high-priority queues. **Freshness:** recrawl by update history/importance. **Dedup:** content by hash (MD5/SHA), URLs by Bloom filter/hash. **Spider-trap defense:** URL length + path-depth caps, robots.txt compliance.
- **Bottleneck & trade-off:** DNS lookups are a top bottleneck ⇒ mandatory DNS cache; politeness delays cap throughput (politeness vs speed); PageRank priority risks starving emerging content (priority vs fairness); 5-yr retention fights recrawl frequency (storage vs freshness).
- **Gotcha:** JS/AJAX pages need server-side rendering to crawl; short per-host timeouts prevent unresponsive hosts from exhausting workers; consistent hashing distributes downloader load and eases recovery.

### 10. Notification System
- **Requirements:** functional — push (iOS/Android), SMS, email; per-type user opt-out; triggered by clients or server-side scheduling | non-functional — 10M push + 1M SMS + 5M email/day, soft-real-time, high reliability, no duplicates, no SPOF.
- **High-level:** service → **Notification Server** (auth via AppKey/AppSecret, validate, fetch metadata) → **Message Queue** (buffer/decouple per channel) → **Workers** poll queue → third-party providers: APNS, FCM, Twilio/Nexmo, SendGrid/Mailchimp.
- **Data / API:** device-token table, user contact/profile table, notification-settings (opt-in/out) table, notification-log DB (audit + at-least-once), event-dedup cache.
- **Deep dive:** **fan-out** through per-channel queues with independently scaled workers. **Dedup:** compare incoming `event_id` against stored history, discard repeats. **Reliability = at-least-once:** persist event to log DB *before* sending, retry failures with exponential backoff. Notification templates for consistency; per-user rate limiting to prevent fatigue; open/click tracking for analytics.
- **Bottleneck & trade-off:** single notification server is a SPOF ⇒ horizontal scale + LB; DB scaling ⇒ separate DB/cache from app servers; volume spikes ⇒ queues absorb bursts + dynamic worker autoscaling driven by queue-depth monitoring.
- **Gotcha:** persist-before-send is what turns "best effort" into at-least-once (but requires dedup to avoid double-send on retry); stale device tokens must be validated/cleaned; each provider has its own rate limits and delivery guarantees.

### 11. News Feed System
- **Requirements:** functional — publish posts (text/image/video), view friends' feeds in reverse-chronological order | non-functional — 10M DAU, up to 5,000 friends/user, near-real-time, low-latency publish + retrieve, web + mobile.
- **High-level:** **publish flow** — client → LB → web servers → Post Service → DB/cache → Fanout Service → friends' feeds; **retrieval flow** — client → LB → web → News Feed Service → cache → DB.
- **Data / API:** `POST /v1/me/feed`, `GET /v1/me/feed` (auth_token). Feed cache stores `<post_id, user_id>` (IDs only, memory-thin). Five caches: News-Feed (post IDs), Content (hot posts), Social-Graph, Action (likes/replies), Counter.
- **Deep dive — fan-out:** **Push/fanout-on-write** precomputes each friend's feed at post time (fast reads, heavy writes for high-degree users); **Pull/fanout-on-read** aggregates at request time (cheap writes, slow reads, good for inactive users); **Hybrid** = push for normal users, pull for celebrities. Fanout worker: fetch friend list from graph DB → filter by per-user prefs (muted/privacy) → enqueue (friendID, postID) → async update feed caches.
- **Bottleneck & trade-off:** **celebrity/hot-key** — a high-follower push explodes write fanout ⇒ hybrid switches those accounts to pull. Async queue fanout scales but yields **eventual consistency** (feed lag). IDs-only feed cache + selective content cache minimizes memory.
- **Gotcha:** configurable cache size limits can evict old posts before all friends fetch them (feed staleness); fanout must honor per-user visibility (muted friends/privacy), not just the raw friend list; queue backlog during spikes cascades into feed-freshness degradation.

### 12. Chat System
- **Requirements:** functional — 1-on-1 + group chat (≤100 members), text ≤100K chars, online/offline presence, multi-device sync, push notifications, permanent history | non-functional — 50M DAU, ms-level real-time, durable connections + messages, availability via service discovery/failover.
- **High-level:** **stateless services** (signup/login/profile behind service discovery) + **stateful chat servers** (persistent WebSocket per client) + **presence servers** (heartbeat) + **API servers** (auth) + **notification servers** (offline) + **KV store** for history.
- **Data / API:** 1-on-1 table PK = `message_id`; group table composite PK = `(channel_id, message_id)`. Storage is **KV store, not RDBMS** — trivial horizontal partitioning, sub-ms random access, RDBMS index bloat causes costly random I/O on the long tail.
- **Deep dive:** **WebSocket** for bidirectional send/receive (vs wasteful polling / inefficient long-polling). **Message ID:** *local per-channel sequence numbers*, not global Snowflake — ordering only needs to be consistent within a channel, avoiding distributed consensus. **Multi-device sync:** each device stores `cur_max_message_id`; a message is "new" when recipient == logged-in user AND `message_id > cur_max_message_id`, preventing dup + guaranteeing convergence. **Presence:** periodic heartbeat; miss beyond ~30s threshold ⇒ offline. **Group fan-out:** copy message into each recipient's message-sync queue/inbox. **Presence fan-out:** pub/sub with a channel per friend-pair. **Service discovery:** Zookeeper picks chat server by geo + capacity.
- **Bottleneck & trade-off:** per-server WebSocket connection limits ⇒ horizontal scale + stateful management cost; group fan-out-to-inbox trades simplicity for storage that grows with group size; presence pub/sub only works for small friend graphs.
- **Gotcha:** global message IDs impose needless distributed consensus — local IDs suffice since ordering is per-channel; without `cur_max_message_id` tracking, multi-device sync duplicates messages; presence fanout and group-inbox explosion both break past small groups / 100+ members and need sharding/redesign.

### 13. Search Autocomplete
- **Requirements:** functional — top-5 suggestions ranked by query popularity, real-time as-you-type, lowercase English only | non-functional — 10M DAU, ~48K peak QPS, <100ms latency, ~0.4GB/day new-query storage, HA.
- **High-level:** two decoupled services — (1) Data Gathering: logs queries → aggregates frequency weekly → rebuilds Trie; (2) Query: reads Trie cache/DB for top-k on a prefix. Flow: type prefix → query service → cached top-k → render.
- **Data / API:** Trie serialized into a document store (MongoDB); frequency table; prefix→node KV map (hash table). `getSuggestions(prefix)`, `updateTrie(freqData)` weekly, `filter(prefix)`. Shard by prefix range.
- **Deep dive:** Trie with **top-k cached at every node** so a prefix lookup returns without subtree traversal/sort; offline weekly aggregation pipeline (append-only analytics logs → aggregators → workers rebuild+persist); prefix capped ~50 chars to bound search space; **multi-level prefix-range sharding** (a-m/n-z, then aa-ag) via a shard-map manager to handle skew; async filter layer strips harmful suggestions.
- **Bottleneck & trade-off:** billions of queries → batch (weekly) chosen over real-time, sacrificing freshness for latency/scale; caching top-k trades staleness for sub-100ms reads.
- **Gotcha:** weekly rebuilds miss mid-week trending topics — need a separate trending/short-window layer. Range sharding alone hotspots on common prefixes ("th","a") — add secondary sharding by frequency within a bucket.

---

## Phần D — Media & geo (14–18)

### 14. YouTube
- **Requirements:** functional — upload + stream to mobile/web/TV | non-functional — 5M DAU/2B MAU, 5B views/day, 150TB/day ingest, ~$150K/day CDN, HA across 80 languages, fast resumable upload, adaptive smooth playback.
- **High-level:** client → API servers (metadata only, not streaming) + original blob storage; transcoding servers → transcoded storage → CDN edge for playback. Upload runs 3 parallel ops: store raw blob, write metadata, kick off transcode → then CDN distribute + completion event queued.
- **Data / API:** original storage (raw), transcoded storage (per-resolution/bitrate variants), temp storage (retry artifacts), metadata DB. APIs: chunked multipart upload, metadata update, stream-init returning CDN URL w/ protocol negotiation.
- **Deep dive:** **chunked+resumable upload** with geo-near ingest hubs; **transcoding DAG** — Preprocessor (GOP-aligned segmentation + DAG gen + temp metadata) → DAG Scheduler (stage into parallel/sequential: split A/V/meta, then encode+thumbnail) → Resource Manager (task/worker/running priority queues) → Task Workers; adaptive bitrate via **MPEG-DASH/HLS/HDS**; **pre-signed URLs** for authorized upload; message queues decouple transcode→CDN→metadata.
- **Bottleneck & trade-off:** transcoding is CPU-bound critical path (DAG parallelizes); storage multiplies with variants → on-demand encode for cold videos vs immediate encode for fast startup; CDN bandwidth cost dominates → serve only popular from CDN, cold from high-capacity servers + ISP partnerships.
- **Gotcha:** transcode boundaries must align to GOP keyframes or seeking silently breaks on legacy players. Temp-storage retries can perpetuate corruption — must classify transient failure (retry) vs data corruption (abort), not blind exponential backoff.

### 15. Google Drive
- **Requirements:** functional — bidirectional sync, resumable up/download, sharing w/ granular permissions, full revision history, change notifications | non-functional — 10M DAU, 500PB total, 10GB/user, 10GB max file, "data loss unacceptable", minimal bandwidth, cross-region redundancy.
- **High-level:** LB → API servers → block servers (fragment into 4MB blocks) → S3 (cross-region); metadata DB (users/files/blocks/versions) + cache; notification service (pub/sub long-polling); cold tier (Glacier). File identity = namespace + relative path (shard per user).
- **Data / API:** tables User, File, Block (hash+location), FileVersion. Upload flow marks metadata "pending" → S3 callback flips to "uploaded". APIs: simple + resumable upload (`uploadType=resumable`), download, `list_revisions`.
- **Deep dive:** **block-level storage** (4MB, compressed+encrypted+content-hashed); **dedup** via hash comparison (single copy, many refs, ~30-50% savings); **delta sync** transfers only changed blocks; version pruning by access pattern; **conflict resolution = first-write-wins, keep both versions** for manual merge, timestamp orders processing; long-polling notification + **offline backup queue** for reconnecting clients.
- **Bottleneck & trade-off:** consistency vs availability — accept sync conflicts, preserve both versions rather than block; storage vs cost via cold tiering (slower retrieval); compression saves bandwidth at CPU cost.
- **Gotcha:** perfect zero-conflict is unachievable at scale — design for graceful duplicate-preservation + user resolution. Notification failures require the offline queue or reconnecting clients miss changes and force a full re-sync, defeating delta-sync savings.

### 16. Proximity Service
- **Requirements:** functional — search businesses by (lat,lng)+radius, owner CRUD on listings, fetch business details | non-functional — 100M DAU, ~5K QPS, 200M businesses, low peak-hour latency, relaxed consistency (batch updates OK).
- **High-level:** two services — stateless read-heavy **LBS** (spatial search) + **Business Service** (CRUD/details). Primary-replica DB clusters (read replicas cut latency), LBs, multi-region.
- **Data / API:** Business table + geospatial-index table. `GET /v1/search/nearby?lat&lng&radius`, `POST/PUT/DELETE /v1/businesses/{id}`. Cache keyed by **geohash string** (not raw GPS).
- **Deep dive:** reject naive 2D bounding-box (full scan, single-axis index can't optimize both). **Geohash** — interleave lat/lng into one string via recursive quadrant subdivision, 12 precision levels; must query neighboring grids for **boundary businesses**. **Quadtree** — recursively split until leaf ≤100 businesses, adapts to density, supports kNN. **Google S2** — Hilbert curve maps sphere→1D, best for geofencing/variable precision. Parallel Redis fetches across neighbor buckets; two Redis instances (geohash→IDs, ID→details).
- **Bottleneck & trade-off:** geospatial index fits in memory (GB) → keep on one server w/ read replicas, shard business detail by ID. Geohash simple but fixed grid vs Quadtree density-adaptive but costly rebuilds vs S2 powerful but complex.
- **Gotcha:** raw-coordinate cache keys miss constantly due to GPS noise/movement — geohash keys tolerate variance within a grid, hugely improving hit rate. Quadtree takes minutes to build for 200M at startup and can't serve during rebuild → roll out incrementally across the pool, never simultaneously.

### 17. Nearby Friends
- **Requirements:** functional — show friends within 5-mile radius w/ distance + timestamp, refresh every few seconds | non-functional — 10M concurrent, ~334K location updates/sec, 400 friends avg, low latency, eventual consistency + occasional loss acceptable.
- **High-level:** mobile → LB → WebSocket server → location cache + history DB → **Redis pub/sub** → subscribed WS servers → friend clients. Plus REST API servers, user DB.
- **Data / API:** location cache = Redis `user_id→(lat,lng,ts)` with TTL eviction; location history = Cassandra (write-optimized). On update, WS server writes cache+history and publishes to the user's channel; friends' WS servers subscribe to their friends' channels.
- **Deep dive:** **distributed Redis pub/sub** (~140 servers for ~14M msg/sec fan-out), channels routed by a **consistent-hash ring** coordinated via Zookeeper/etcd; stateful WebSockets for bidirectional push (no polling); **geohash channels** enable random-nearby-person subscription without explicit friend lists.
- **Bottleneck & trade-off:** Redis pub/sub cluster is the critical path (140 servers). Eventual consistency chosen over strong to cut complexity. Scaling pub/sub nodes triggers **resubscription storms** → mitigate with consistent hashing + off-peak changes.
- **Gotcha:** pre-allocating channels for all 100M users costs ~200GB RAM but avoids runtime channel-creation overhead. "Whale" users at the friend cap concentrate load on one WS server — handle via WS autoscaling, not special-case logic.

### 18. Google Maps
- **Requirements:** functional — periodic location updates, A→B navigation, multi-zoom rendering, traffic-aware ETA, multiple travel modes | non-functional — accuracy (no wrong directions), smooth rendering, data/battery efficiency, 1B DAU, 5M nav QPS (1M peak), low-latency tiles via CDN.
- **High-level:** three services — Location (records every t sec, batched, Cassandra + Kafka stream), Navigation (geocode → route planner → ETA → ranker), Map Rendering (CDN tiles by geohash+zoom). Flow: input → geocode → shortest-path over routing tiles → ETA ML → ranker → push via WebSocket.
- **Data / API:** routing tiles in S3 (intersections=nodes, roads=edges), user location Cassandra (PK=user_id, CK=timestamp), geocoding cache Redis, map tiles 256×256 in CDN. `POST /v1/locations` (batched tuples), `GET /v1/nav?origin&destination`, `GET /tiles/{geohash}`.
- **Deep dive:** **map tiling** — zoom 0 = one 256×256 world tile, each level quadruples count, client fetches only viewport tiles; geocoding via GIS interpolation (+reverse); **hierarchical routing tiles** prevent full-world graph traversal, algorithm picks detail level by route distance; **modified Dijkstra/A*** stitches neighbor tiles as it advances; **ETA via ML** on historical + real-time traffic; **adaptive rerouting** stores each navigating user's path tiles so traffic incidents find affected users with minimal DB footprint.
- **Bottleneck & trade-off:** raster (CDN-cacheable, bandwidth-heavy) vs vector tiles (bandwidth-cheap, client-renders); client-side vs server-side geohash calc; location favors availability over consistency; storing all navigators' tiles pressures DB (hierarchical storage mitigates).
- **Gotcha:** client-side batching of location updates cuts server load dramatically while keeping acceptable accuracy. Map-projection choice (Web Mercator) locks tiling/coordinate/geocoding architecture platform-wide — changing it later for billions of users is prohibitively expensive.

---

## Phần E — Data infrastructure (19–24)

### 19. Distributed Message Queue
- **Requirements:** functional — pub/sub topics, repeatable consumption (not delete-on-read), in-partition ordering, configurable delivery semantics, 2-week retention with log truncation | non-functional — configurable for high throughput (log aggregation) or low latency, horizontally scalable, durable replicated persistence.
- **High-level:** producers (with embedded routing/batching layer) → brokers holding topic partitions (shards) → consumers in consumer groups; ZooKeeper for metadata/leader-election/discovery; WAL-based data storage.
- **Data / API:** message = {key, value, topic, partitionID, offset, timestamp, size, CRC}; address a message by `<topic, partition, offset>`; partition key (e.g. user_id) picks partition; each consumer group tracks its own offsets. Constraint: consumers ≤ partitions for ordering.
- **Deep dive:** WAL with immutable append + sequential disk writes; segments split active/read-only so expired segments drop without blocking writes. ISR = replicas within `replica.lag.max.messages`; leader commits only when ISR ack. ACK levels 0/1/all trade durability for latency. Delivery: at-most-once (commit offset before processing), at-least-once (commit after, retry → dup), exactly-once (distributed txn, costly). Pull + long-poll consumers self-pace. Rebalancing: coordinator detects membership via heartbeat, group leader computes partition assignment, broadcasts.
- **Bottleneck & trade-off:** batch size = throughput vs latency knob; ISR-all durability blocks partition if any replica stalls; rebalancing pauses all consumption so high group churn kills throughput. Data lost only if all replicas of a partition die.
- **Gotcha:** adding partitions does NOT backfill history — only new messages route there, so keyed ordering across a resize is not preserved. Exactly-once is usually faked via idempotent consumer + at-least-once rather than true distributed txns.

### 20. Metrics Monitoring and Alerting System
- **Requirements:** functional — collect/store/query metrics, dashboards, rule-based alerting to Email/SMS/PagerDuty/webhook | non-functional — 100M DAU, 1000 pools × 100 machines, ~10M metrics, 1yr tiered retention (raw 7d / 1-min 30d / 1-hr 1y), low dashboard+alert query latency, no missed critical alerts. Out of scope: logs, tracing.
- **High-level:** sources → collectors → Kafka queue → stream consumers (Flink/Spark/Storm) → time-series DB → query service → visualization (Grafana) + alert manager.
- **Data / API:** time-series point = metric name + tags/labels + timestamp + value (line protocol, e.g. `CPU.load host=web01,region=us-west <ts> 50`). Write-heavy, spiky reads (~85% queries hit last ~26h).
- **Deep dive:** pull (Prometheus, service-discovery on `/metrics`, easy health-check/debug, firewall pain) vs push (agents, handles short-lived jobs + complex nets, UDP low-latency, obscures failures); large orgs support both. TSDB (InfluxDB/Prometheus, 250k+ writes/s) — general/NoSQL DBs unfit. Cardinality control (cap unique label combos), double-delta timestamp encoding, downsampling to lower resolution over time, cold storage. Kafka buffer prevents loss on DB outage. Alert manager evaluates YAML rules, dedups/merges/retries, state in Cassandra, fires via Kafka fan-out.
- **Bottleneck & trade-off:** aggregation placement — agent (simple, low loss) vs pipeline (fewer DB writes, loses precision) vs query-time (raw kept, slow queries). Kafka adds a failure buffer at cost of operational complexity.
- **Gotcha:** cardinality explosion — appending unbounded tags (request IDs) inflates the index and degrades queries. Standard SQL can't express moving averages/downsampling cleanly — need PromQL/Flux.

### 21. Ad Click Event Aggregation
- **Requirements:** functional — aggregate click count per ad_id over time windows, top-100 ads/minute, filter by ip/user_id/country | non-functional — 1B clicks/day, 2M ads, 10K avg / 50K peak QPS, few-minutes e2e latency, exactly-once correctness (billing/RTB), tolerate delayed/duplicate/partial-failure, ~3TB/month raw.
- **High-level:** Kafka → stream aggregation (map-reduce style) → Cassandra → query API. Kappa architecture (single stream engine; historical recompute reuses same pipeline).
- **Data / API:** raw table {ad_id, ts, user_id, ip, country} (cold); aggregated {ad_id, click_minute, filter_id → count} (hot); star schema pre-aggregates dimension combos.
- **Deep dive:** exactly-once = atomic distributed txn writing message offset + aggregation result together (blocks reprocessing on failed ack). Event-time (not processing-time) windows + watermark extension for late/out-of-order events. Tumbling windows for per-minute counts, sliding for rolling top-N. Dedup via idempotency/txn. Daily reconciliation batch compares raw vs aggregated to catch anomalies.
- **Bottleneck & trade-off:** hotspot on popular ads → global-local aggregation or split-distinct offloads subsets to peers. Scale by partitioning MQ (geo/ad_id) + consumer groups, adding map-reduce nodes (YARN), Cassandra consistent-hash auto-rebalance. Kappa (one engine) vs Lambda (dual path, more accurate but complex).
- **Gotcha:** longer watermark catches more late events but raises latency — a direct correctness/latency dial. Retaining raw events costs storage but is the only way to backfill when an aggregation bug is found later.

### 22. Hotel Reservation System
- **Requirements:** functional — browse hotels, reserve by room-type (not specific room), cancel, admin, daily pricing, 10% overbooking, upfront payment | non-functional — 5000 hotels, 1M rooms, ~240k reservations/day (~3 QPS avg, high peak-season concurrency), read-heavy, ACID critical.
- **High-level:** stateless microservices behind API gateway (Hotel, Rate, Reservation, Payment) over gRPC; reservation+inventory share one DB for ACID.
- **Data / API:** `room_type_inventory(hotel_id, room_type_id, date, total_inventory, total_reserved)` (~73M rows, CRON pre-populated); `reservation(id, user_id, hotel_id, room_type_id, start/end_date, status)`. Shard key `hash(hotel_id) % N`. Availability: `total_reserved + requested ≤ 110% × total_inventory`.
- **Deep dive:** idempotency via globally unique `reservation_id` + DB unique constraint (dedups retried client requests). Concurrency: pessimistic (`SELECT…FOR UPDATE`, deadlock/scale risk), optimistic (row version, cheap writes but rollback spikes under contention), or DB `CHECK` constraint — optimistic/constraint recommended for this low QPS. Redis inventory cache keyed `hotelID_roomTypeID_date`, synced via CDC (Debezium); DB stays source of truth.
- **Bottleneck & trade-off:** stateful DB is the limit → shard by hotel_id (e.g. 30k QPS / 16 shards = ~1875 QPS/shard). Sacrifice pure microservice isolation (shared DB) for ACID inventory.
- **Gotcha:** cache↔DB divergence forces users to refresh stale availability — acceptable since DB validates on write. Overbooking `110% ×` boundary needs exact integer math — off-by-one either rejects valid bookings or allows oversales.

### 23. Distributed Email Service
- **Requirements:** functional — auth, send/receive over SMTP+HTTP, fetch, filter, search, anti-spam, attachments | non-functional — 1B users, 100k emails/s, ~2190 PB/yr, no data loss (replication), geo-redundant availability, trade availability for consistency during partitions.
- **High-level:** SMTP (in/out) + HTTP load balancers → web/real-time servers (REST + WebSocket) → message queues (outgoing/error) → SMTP workers; metadata DB + Redis cache + object store (attachments) + search (Elasticsearch/LSM).
- **Data / API:** partition key = user_id (one user's data collocated, so no email sharing). Folders(user_id, folder_id); Emails(user_id, folder_id, email_id=timeuuid → subject/body/headers/to/cc); Attachments(user_id, email_id, filename → S3 key); denormalized read/unread tables for filtering without scans.
- **Deep dive:** send path = rate-limit → validate size/domain → spam check → queue → SMTP workers → dest → Sent folder. Receive = SMTP LB → accept policy → extract attachments to S3 → workers → store/cache/index → WebSocket push. Custom metadata DB (single-digit-MB column cap, strong consistency, incremental backup). Search partitioned by user_id, Kafka decouples mutation from async reindex, LSM-tree write optimization. Deliverability: dedicated IPs, 2-6wk IP warmup, SPF/DKIM, fast spammer bans, ISP feedback loops.
- **Bottleneck & trade-off:** file-per-email disk I/O doesn't scale → custom sequential-access DB. Growing outgoing queue signals bottleneck → scale consumers or retry with exponential backoff. Leader-follower trades write availability during failover for consistency.
- **Gotcha:** NoSQL denormalization forces duplicate read/unread tables to filter at scale. Separate marketing vs transactional mail infra — shared IPs let spam reputation damage all mail's deliverability.

### 24. S3-like Object Storage
- **Requirements:** functional — create bucket, upload/download, versioning, list objects, handle small (<1MB) and large (>64MB) objects | non-functional — 100 PB/yr, 6-nines durability (99.9999%), 4-nines availability, cost-efficient.
- **High-level:** LB → stateless API service (orchestrates metadata store + data store + IAM) → data nodes (payload) + metadata store; metadata separated from contents (Unix-FS analogy) for independent scaling.
- **Data / API:** Buckets table (small, single server + read replicas); Objects table sharded by `hash(bucket_name, object_name)` to avoid hotspots; denormalized listing table sharded by bucket_id for prefix queries. Immutable objects — delete writes a tombstone version; versioning via TIMEUUID → unique object_id per version.
- **Deep dive:** data-routing service asks placement service (5-7 node Paxos/Raft holding virtual cluster map + heartbeats) → consistent hashing picks data nodes. Replication (3 copies, 200% overhead, 6 nines, low latency) vs erasure coding (8+4, 50% overhead, 11 nines, higher CPU + multi-fetch reconstruct). Durability math off 0.81% annual HDD failure across independent failure domains (racks/DCs); per-file + per-object checksums catch silent corruption. WAL merges small objects into ~GB files (avoids inode exhaustion), SQLite per node maps object_id → (filename, offset, size). Multipart upload: independent chunks, per-part etag (MD5), reassemble on completion. GC: lazy tombstone deletion, orphan part cleanup, compaction copies live objects to new files then drops old via DB txn.
- **Bottleneck & trade-off:** listing across object-name-sharded metadata requires scatter-gather over all shards → mitigated by bucket-sharded denormalized listing table. Strong consistency (primary replicates before ack) chosen over lower latency; EC cuts cost but raises access latency vs replication.
- **Gotcha:** sharding by bucket_id imbalances when one bucket holds billions of objects — object-name sharding fixes load but complicates listing. WAL small-object merge causes lock contention when multiple cores write one file — must pin files to cores, adding operational complexity.

---

## Phần F — Real-time & tài chính (25–28)

### 25. Real-time Gaming Leaderboard
- **Requirements:** functional — top-10 list, a user's own rank, optionally players around a user | non-functional — 5M DAU / 25M MAU, ~2,500 QPS score updates + 50 QPS queries, real-time (ms not batched) score reflection, HA across monthly tournament resets.
- **High-level:** Game server validates match outcome → Leaderboard Service updates score in Redis; client reads top-10/own rank from Leaderboard Service. MySQL holds profiles + audit trail; optional Redis cache for user details. Direct client→leaderboard writes rejected (security); no MQ (no downstream consumer).
- **Data / API:** Redis **sorted set** per tournament (`leaderboard_feb_2021`); ~650MB for 25M users. `ZINCRBY key 1 user_id`, `ZREVRANGE key 0 9 WITHSCORES`, `ZREVRANK key user_id`. DynamoDB alt: PK=`game_month_partition#`, SK=`score`, write-shard suffix `user_id % N`.
- **Deep dive:** Sorted set = hashmap(user→score) + **skip list** giving O(log N) insert/rank vs O(N) linked list (64 nodes: 11 hops vs 62). Sharding at 500M scale: **range partition by score band** ([0-100],[100-500]) so top-10 hits the top shard and a user's global rank = intra-shard rank + count of all users in higher shards (`INFO keyspace`, O(1)). Hash/Redis-Cluster sharding forces scatter-gather + merge and has no clean rank. Tie-break by last-game timestamp (secondary sort key). DynamoDB at billion scale: **percentile approximation** via periodic cron instead of exact rank.
- **Bottleneck & trade-off:** single Redis instance caps ~50M DAU → range-shard. Range partitioning solves top-K + rank cleanly but needs manual boundary management; hash partitioning is operationally simple but scatter-gather latency scales with shard count. Chose range for query cleanliness.
- **Gotcha:** (1) Static month-based partition = all traffic on current month → hotspot; fix with write-shard suffix `month + (user_id % N)`. (2) Skip-list index roughly doubles memory — provision 2x on write-heavy nodes for snapshots; recover after outage by replaying MySQL audit/WAL, so you must log every update, not just current state.

### 26. Payment System
- **Requirements:** functional — pay-in (collect on behalf of merchants), pay-out (disburse to sellers), cards via third-party PSP (no card storage → PCI) | non-functional — strong consistency > performance, fault tolerance for failed payments, nightly reconciliation, only ~1M txns/day (~10 TPS) so throughput is not the constraint.
- **High-level:** Payment Service (orchestrates, AML/risk) → Payment Executor → PSP → Card Scheme (Visa/MC); in parallel Wallet Service (merchant balance) + Ledger (double-entry). Pay-out reverses direction via A/P provider (e.g. Tipalti). Async pub-sub: completion fans out to wallet/ledger/notification independently.
- **Data / API:** `payment_events`(checkout_id PK, buyer/seller, is_payment_done); `payment_orders`(payment_order_id PK **= idempotency key sent to PSP**, amount **stored as string not double**, currency, status enum NOT_STARTED→EXECUTING→SUCCESS/FAILED, ledger_updated/wallet_updated flags). `POST /v1/payments`, `GET /v1/payments/{id}`. SQL chosen for ACID + financial track record.
- **Deep dive:** **Double-entry ledger** (every txn = debit + credit, sum always 0) → full traceability. **Hosted payment page**: register with PSP → token → redirect user → PSP processes → webhook back, so card data never touches your servers. **Idempotency** via UUID key + DB unique constraint (dup insert fails, returns existing) + PSP nonce dedup. **Retry** with exponential backoff / `Retry-After`, terminal failures → **DLQ**. **Reconciliation**: nightly PSP settlement file diffed against ledger+wallet, mismatches bucketed auto/manual/investigate.
- **Bottleneck & trade-off:** sync HTTP is simple but couples services and blocks the flow on any downstream outage → chose **async event-driven** (scalable/resilient) accepting eventual consistency. For reads, serve all reads+writes from **primary** (replicas only for failover) to dodge replication-lag inconsistency; alt is consensus DB (CockroachDB/Yugabyte).
- **Gotcha:** (1) PSP succeeds but wallet/ledger crashes before state update → naive retry double-charges; combination of PSP-layer idempotency + exactly-once retry queue + reconciliation catches it. (2) User is redirected back **before** the async webhook lands → show "pending" and reconcile via webhook or poll PSP.

### 27. Digital Wallet
- **Requirements:** functional — balance transfer between two accounts with ACID guarantees, idempotency (transaction_id), full reproducibility by replaying events from inception | non-functional — 1M TPS (2M ops @ 2 legs/transfer), 99.99% availability, single relational node baseline only ~1,000 TPS, everything auditable/recoverable.
- **High-level:** Reverse proxy → **Saga/TC-C coordinator** (writes phase-status record, picks partitions) → per-partition **Raft group leader** validates command, emits event, replicates → read state machine applies event and pushes response back → coordinator sends 2nd-leg command → confirms to user. RocksDB local state, HDFS snapshots, CQRS read side.
- **Data / API:** Account state RocksDB `{account_id: balance}`; **immutable append-only event log** (event id, account, delta, ts, cmd ref) on local disk + Raft; phase-status table (txn id, try status, 2nd-phase name/status, out-of-order flag); command `{txn_id, from, to, amount:string, currency, ts}`. `POST /v1/wallet/balance_transfer`.
- **Deep dive:** Distributed txn: **2PC** (single txn, heavy lock contention + coordinator SPOF) vs **TC/C** (two independent committed txns: Try reserves/deducts, Confirm adds, Cancel compensates — parallelizable, lower latency) vs **Saga** (linear ordered ops, reverse-order compensation). **Event sourcing**: Command (non-deterministic, may fail, 0+ events) vs Event (immutable deterministic fact); balance = sum of events; **deterministic state machine does no external I/O** so replay always reproduces state → answers "balance at time T", verify correctness, test new code against old event log. **CQRS**: read-only state machines rebuild views, evolved poll → proxy-batched poll → **push**. **Raft** replicates only the event log (only thing needing high reliability). mmap append-only local disk + RocksDB LSM lift single node 1K→10K TPS.
- **Bottleneck & trade-off:** single Raft group caps throughput → shard into many groups orchestrated by TC/C (adds cross-shard latency). Coordinator is orchestration bottleneck. TC/C over 2PC = parallel + fast but compensating-logic complexity and brief inconsistent windows; local disk+mmap over Kafka = no network latency but stateful, needs Raft for durability.
- **Gotcha:** (1) **You cannot regenerate events from commands** — commands are non-deterministic, so only the event log (not the command log) needs Raft replication for DR. (2) Mid-transfer there's a window where sender is debited but receiver not yet credited; enforce **deduct-before-add** invariant + out-of-order flag so a Cancel arriving before its Try can't double-spend.

### 28. Stock Exchange
- **Requirements:** functional — place/cancel **limit** orders (no market orders), real-time matching + order-book visibility, execution history; risk (daily volume cap e.g. 1M shares, fund verification + reservation, KYC); L2 feed + candlesticks | non-functional — ≥99.99% uptime (~8.6s/day), round-trip ms → tens of µs after tuning with focus on **99p**, 215K peak QPS, 1B orders/day over 100 symbols, deterministic + FIFO fairness, synchronized data distribution.
- **High-level:** Client Gateway (auth/validate/rate-limit, lightweight) → Order Manager (lifecycle + risk + fund check, held as a **library**) → **Sequencer** (stamps every inbound order/outbound fill with a seq id) → **Matching Engine** per symbol → fills back through sequencer → gateway. Non-critical: Market Data Publisher (rebuilds book/candles, multicast) + Reporter (async DB for compliance).
- **Data / API:** Order book = `PriceLevel{limitPrice, totalVolume, doubly-linked-list<Order>}`, `Book{Map<Price,PriceLevel>, bestBid/bestOffer}`, plus `Map<OrderID,Order>` for O(1) cancel. `POST /v1/order`, `GET /execution`, `GET /marketdata/orderBook/L2?depth`, `GET /marketdata/candles?resolution`.
- **Deep dive:** **Single gigantic server**, all critical components colocated, IPC via mmap in `/dev/shm` (no disk, no network, no logging on hot path); matching loop in a tight while-loop with **CPU pinning**, no locks → µs latency. **Sequencer** = single-writer determinism: same seq → same result on replay, wall-clock irrelevant, gives FIFO fairness + exactly-once + fast recovery. **FIFO price-time priority**: match at best opposite price, consume queue head-first. Order book ops all **O(1)**: add at tail, match from head, cancel via orderMap back-reference. **Event sourcing** stores immutable transitions → replay to recover; HA = leader processes+publishes, backup processes but suppresses output until promoted (heartbeat failover, Raft leader election, reliable-UDP event-store replication across DCs). Market data via **reliable-UDP multicast** for simultaneous delivery; ring buffers + cache-line padding avoid GC/contention.
- **Bottleneck & trade-off:** network calls between order manager↔matching engine → collapse into single-server mmap (kills network latency but caps vertical scale). GC pauses spike 99p → mmap + pre-allocated buffers + low-GC language (C++/Go). Multicast fairness vs packet loss on congestion → reliable UDP w/ retransmit (adds latency on loss).
- **Gotcha:** (1) **Determinism ≠ latency determinism** — sequencer guarantees reproducible results but 99p latency variance must be tracked separately; a few users' spikes can destabilize latency-sensitive algos. (2) **FIFO incentivizes cancel/re-place churn** — makers refresh orders to keep queue priority, inflating order-volume metrics; and a systemic bug hits primary + all replicas equally, so event sourcing aids recovery but not bug-immunity (needs chaos testing).

---

## Cách dùng nhanh

1. Mô tả app cần thiết kế → chạy [[system-design]] (4-step + chia agent).
2. Bước deep-dive: bài toán khớp mục nào ở trên → mượn **Deep dive** + né **Gotcha** của mục đó.
3. Hầu hết app thật = ghép nhiều mảnh: (feed/chat) + notification + payment + search + storage.
4. Kỹ thuật tái dùng nhiều nhất: idempotency (booking/payment/wallet), fan-out push/pull/hybrid
   (feed/notification/nearby), event sourcing + replay (wallet/exchange), consistent hashing +
   sharding (mọi tầng data), geohash/quadtree (mọi bài geo), sorted-set (mọi bảng xếp hạng).
