# System Architecture: Odoo 20 Demo Deployment (odoo20.vextersoft.com)

## 1. High-Level Overview
`odoo20.vextersoft.com` is a containerized, production-grade deployment of **Odoo 20.0** configured for internal demonstration, capability benchmarking, and module testing within VexterSoft.

The deployment provides zero-trust public access via a Cloudflare Tunnel, eliminating exposed public host ports while ensuring end-to-end SSL/TLS termination, edge caching, and DDoS mitigation. In addition, a local development environment (`docker-compose.yml`) mirrors production configurations with exposed local port `8020` for pre-deployment validation.

---

## 2. Infrastructure Topography & Networking

```
+-------------------------------------------------------------+
|                      Internet User                          |
+-------------------------------------------------------------+
                              |
                              | HTTPS (Port 443)
                              v
+-------------------------------------------------------------+
|               Cloudflare Edge Network                       |
|           (SSL Termination, DDoS, Edge Cache)               |
+-------------------------------------------------------------+
                              |
                              | Encrypted Tunnel (QUIC/TLS)
                              v
+-------------------------------------------------------------+
|                 Cloudflare Tunnel Ingress                   |
|                   (vextersoft-tunnel)                       |
+-------------------------------------------------------------+
                              |
          [vextersoft-tunnel-egress Network]
                              |
                              v
+-------------------------------------------------------------+
|               Odoo 20 Web Container                         |
|             (odoo20-web | odoo:20.0)                        |
|                    Port 8069                                |
|  - Extra Addons: /mnt/extra-addons/stratos_crm_rfp          |
|  - Extra Addons: /mnt/extra-addons/stratos_social           |
+-------------------------------------------------------------+
                              |
               [odoo20-private Network] (Internal only)
                              |
                              v
+-------------------------------------------------------------+
|             PostgreSQL 16 Database                          |
|         (odoo20-db | postgres:16-alpine)                    |
|                    Port 5432                                |
+-------------------------------------------------------------+
```

---

## 3. Core Software Stack & Addons

| Component | Technology | Version | Purpose |
| :--- | :--- | :--- | :--- |
| **Application Layer** | Odoo Community / Enterprise Base | `20.0-20261102` | Core ERP & business application platform |
| **Database Layer** | PostgreSQL | `16-alpine` | Relational data persistence & transactional integrity |
| **Custom Addon 1** | `stratos_crm_rfp` | `20.0.1.1.0` | International RFP tracking, deadline crons, and RFP dashboards |
| **Custom Addon 2** | `stratos_social` | `20.0.1.2.0` | Stratos Social Marketing for Meta, YouTube, and TikTok posting |
| **Custom Addon 3** | `vexter_executive_hub` | `20.0.1.0.0` | Multi-company Chairman & Executive Command Center (zero dummy data) |
| **Ingress & Egress** | Cloudflare Tunnel (`cloudflared`) | Latest | Secure reverse proxy without open inbound firewall ports |
| **Stack Management** | Portainer (Git Repository Stack) | Latest | Continuous deployment via GitHub pull-and-redeploy (no SSH needed) |
| **MCP Gateway** | Alamia OdooBridge (`packages/alamia-odoobridge`) | `0.1.2` | Guarded FastMCP gateway (JSON-2 + XML-RPC) wired to `odoo20.vextersoft.com` via `stdio` |
| **Local Proxy** | Direct host bind | Port `8020` | Local developer inspection and sanity testing |

---

## 4. Custom Addons Architecture & Mounting Invariants

### Docker Build vs. Host Bind Mounts
In Portainer Git Repository Stacks (especially Portainer CE), relative host bind mounts (such as `./addons/...`) do not resolve against the host filesystem because Portainer manages its clone in internal storage (`/data/compose/<id>`). Attempting relative host bind mounts results in Docker creating an empty directory on the host, causing Odoo to skip `/mnt/extra-addons` as invalid.

**Architectural Solution**:
1. **Production (`docker-compose-prod.yml`)**:
   - Uses `build: .` with a multi-stage/lean `Dockerfile` inheriting from `odoo:20.0`.
   - The custom addons (`stratos_crm_rfp` and `stratos_social`) are copied directly into `/mnt/extra-addons` during the Docker image build.
   - Ownership is set to `odoo:odoo`.
   - This eliminates all host path dependencies and makes the image self-contained and reproducible.
2. **Local Development (`docker-compose.yml`)**:
   - Uses `build: .` with additional local volume mounts for active code iteration and hot-reloading.

### Module Specifications
1. **`stratos_crm_rfp`**:
   - Technical name: `stratos_crm_rfp`
   - Dependencies: `crm`
   - Assets: Backend dashboard bundle (`web.assets_backend`) with custom OWL JS widget, XML template, and SCSS.
   - Automation: Automated reminder crons (`ir_cron_data.xml`) for submission deadlines.
2. **`stratos_social`**:
   - Technical name: `stratos_social`
   - Dependencies: `base_setup`, `mail`, `utm`
   - Python Dependencies: `requests >= 2.31.0`
   - Security: Multi-level security access groups (`User`, `Manager`) defined in `stratos_social_security.xml` and `ir.access.csv`.
   - Channels: Meta Graph API (Facebook/Instagram), Google YouTube v3 Data API, TikTok Content Posting API.
3. **`vexter_executive_hub`**:
   - Technical name: `vexter_executive_hub`
   - Dependencies: `project`, `account`, `crm`, `mail`
   - Assets: OWL 2 `ExecutiveDashboard` client action (`vexter_executive_hub.dashboard`, path `executive-hub`) showing single-company or consolidated group view across all companies allowed for the user.
   - Clean-Slate Invariant: Displays strictly live database aggregates in each company's real currency (e.g., `PKR` / `Rs.`), never static sample/USD placeholders.

---

## 5. Network Isolation & Security Architecture

### Zero Public Inbound Ports on Production
- In production (`docker-compose-prod.yml`), no host ports are bound.
- Ingress is mediated exclusively through the Docker bridge network `vextersoft-tunnel-egress`.

### Multi-Tier Network Segmentation
1. **`vextersoft-tunnel-egress` (External Bridge)**:
   - Shared exclusively with the Cloudflare Tunnel agent.
   - Only `odoo20-web` is joined to this network; the database is completely isolated.
2. **`odoo20-private` (Internal Bridge, `internal: true`)**:
   - Strictly isolated between `odoo20-web` and `odoo20-db`.

---

## 6. Storage & Persistence Invariants

1. **Database Data Volume (`odoo20-db-data` / `odoo20-local-db-data`)**:
   - Mount: `/var/lib/postgresql/data`
   - Invariant: Persists PostgreSQL tables, indexes, and write-ahead logs (WAL).
2. **Filestore Volume (`odoo20-web-data` / `odoo20-local-web-data`)**:
   - Mount: `/var/lib/odoo`
   - Invariant: Contains Odoo filestore (`/var/lib/odoo/filestore`), attachments, and session stores.

---

## 7. AI Agent Integration (Alamia OdooBridge MCP Gateway)

- **Location**: `packages/alamia-odoobridge/` (copied from `e:\myapps\odoo-mcp` and isolated within this repo; `e:\myapps\odoo-mcp` remains untouched).
- **Transport**: Wired into Antigravity's global `mcp_config.json` as `odoo20-bridge` over `stdio`, using `PYTHONPATH` pointing strictly to this repo's `src/` and `--env-file E:\myapps\odoo20.vextersoft.com\.env`.
- **Dual Adapter Strategy (`ODOO_ADAPTER=auto`)**:
  - **JSON-2 (`/json/2/<model>/<method>`)**: Native Odoo 19+/20.x HTTP API with Bearer API key and `X-Odoo-Database: odoo20`. Probes `res.users/has_access` (falling back to `check_access_rights` on HTTP 404).
  - **XML-RPC (`/xmlrpc/2/...`)**: Automatic fallback if JSON-2 probe fails or username/password auth is used.
- **Policy Configuration**: `BRIDGE_EXECUTION_POLICY=controlled_writes`, `BRIDGE_ALLOW_UNLINK=false`, and `ir.module.module` removed from `BRIDGE_DISALLOWED_MODELS` so installed modules (e.g., `project`, `stratos_crm_rfp`, `stratos_social`) can be inspected.
- **Production Compose Boundary**: Root `docker-compose-prod.yml` is intentionally unchanged for Portainer Git Stack stability.
