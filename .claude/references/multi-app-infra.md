# Multi-App Infrastructure

> Rules for running multiple applications on shared infrastructure. Overrides any single-app assumptions elsewhere.

---

## Core Rules

| Rule | Dev VPS | Prod VPS |
|------|---------|----------|
| **Servers** | One shared VPS for all apps | One dedicated VPS per app |
| **Ports** | Each app uses a unique external port set | Standard ports (80/443) |
| **Database** | Each app has its own DB (separate name or instance) | Each app has its own DB on its own VPS |
| **Domain** | Subdomain per app: `appN.dev.domain.com` | Dedicated domain or prod subdomain |
| **Nginx** | One shared nginx, routes by subdomain | Dedicated nginx on each VPS |

---

## Port Registry — Dev VPS

Register every app here. **No duplicate external ports.**

| App | API port | Frontend port | DB port | Redis port | Notes |
|-----|----------|---------------|---------|------------|-------|
| TaskFlow | 8080 | 3000 | 5432 | 6379 | Running (Trello_Infra) |
| App 2 | 8082 | 3002 | 5434 | 6381 | |
| App 3 | 8083 | 3003 | 5435 | 6382 | |
| App 4 | 8084 | 3004 | 5436 | 6383 | |

> When adding a new app: pick the next unused row. Never use a random port.

Internal container ports (`8080`, `5432`, `6379`) may be identical across apps — Docker network isolation keeps them separate. Only **external ports** (left side of `:`) must be globally unique on the host.

---

## Folder Layout — Dev VPS

```
/opt/
├── trello/              # TaskFlow (API port 8080)
│   ├── Trello_Infra/
│   │   ├── docker-compose.yml
│   │   └── .env
├── app2/                # Next app (API port 8082)
│   ├── docker-compose.yml
│   └── .env
└── app3/
    ├── docker-compose.yml
    └── .env
```

---

## Nginx Config — Dev VPS (Subdomain Routing)

```nginx
# /etc/nginx/sites-available/taskflow-dev
server {
    server_name app1.dev.[ask owner: DEV_DOMAIN];
    location /api/ { proxy_pass http://localhost:8080; }
    location /     { proxy_pass http://localhost:3000; }
}

# /etc/nginx/sites-available/app2-dev
server {
    server_name app2.dev.[ask owner: DEV_DOMAIN];
    location /api/ { proxy_pass http://localhost:8082; }
    location /     { proxy_pass http://localhost:3002; }
}
```

DNS: wildcard A record `*.dev.[ask owner: DEV_DOMAIN]` → Dev VPS IP.

---

## Prod VPS — One VPS Per App

Each app on prod gets a dedicated VPS. Treat it as if only one app exists:

```
Prod VPS (App N only)
  ├── nginx :443 (SSL termination, Let's Encrypt)
  │     ├── /api/* → api-container:8080
  │     └── /*     → web-container:80
  ├── PostgreSQL :5432 (internal only — NOT exposed)
  └── Redis :6379 (internal only — NOT exposed)
```

**Required firewall rules on every Prod VPS:**
- Allow: 22 (SSH), 80 (HTTP), 443 (HTTPS)
- Block: everything else from the internet

---

## Checklist — Adding a New App

### Dev VPS
- [ ] Pick an unused port set from the Port Registry above
- [ ] Update the Port Registry table with the new app
- [ ] Create `/opt/appN/` with `docker-compose.yml` and `.env`
- [ ] External ports in `docker-compose.yml` match the Port Registry
- [ ] Add nginx server block for `appN.dev.domain.com`
- [ ] Add DNS record `appN.dev.domain.com` → Dev VPS IP
- [ ] Verify: `curl http://appN.dev.domain.com/api/health` returns 200

### Prod VPS (new app = new VPS)
- [ ] Provision a new VPS — do not share with another app
- [ ] Record the IP in `DOCS/DEVOPS_CONFIG.md`
- [ ] Configure SSH keys, firewall, and deploy user
- [ ] Set up domain and SSL
- [ ] Deploy following the workflow in `deploy-workflow.md`

---

## Anti-patterns

- Using duplicate external ports on Dev VPS without updating the Port Registry
- Sharing one database between two apps (even on Dev)
- Running two apps on the same Prod VPS
- Exposing DB ports (5432, 3306, 27017) to the internet on Prod
- Not recording ports in the Registry — causes conflicts for teammates
