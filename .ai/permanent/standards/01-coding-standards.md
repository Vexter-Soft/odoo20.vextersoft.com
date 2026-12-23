# Operational & Deployment Standards: Odoo 20

## 1. Container Configuration Standards
1. **Pinned Tags**: Base images must always specify explicit major/minor releases (e.g. `odoo:20.0`, `postgres:16-alpine`), never generic `latest`.
2. **Explicit Healthchecks**: State-dependent backend services (such as PostgreSQL) must implement active Docker healthchecks before downstream dependents (`odoo20-web`) start.
3. **Graceful Restart**: All continuous services must specify `restart: unless-stopped`.

---

## 2. Security & Network Invariants
1. **No Unnecessary Port Bindings**:
   - Web application traffic must route exclusively through internal or egress bridge networks to the tunnel daemon.
   - Database ports (`5432`) must never be mapped to host ports or attached to egress networks.
2. **Mandatory Environment Variable Interpolation**:
   - Sensitive credentials like `POSTGRES_PASSWORD` must use required shell/compose expansion (`${VARIABLE:?Error message}`) to prevent containers from booting with blank or default passwords.
3. **TLS & Edge Headers**:
   - The Cloudflare Tunnel terminates SSL. If proxy headers are required by Odoo, configure `proxy_mode = True` in `/etc/odoo/odoo.conf` or pass appropriate command arguments (`--proxy-mode`).

---

## 3. Data Integrity & Volume Lifecycle
1. **Named Volumes**: All container storage layers holding persistent state (database records, uploaded files, attachments, sessions) must reside on named Docker volumes.
2. **Backup Invariant**: Before database updates, module upgrades, or migration tests, perform a consistent snapshot:
   - PostgreSQL dump via `docker exec odoo20-db pg_dump -U odoo postgres > backup.sql`.
   - Filestore archive from `/var/lib/odoo/filestore`.

---

## 4. Odoo 20 Module & Customization Rules
1. **Module Manifests**: Any custom modules developed for this instance must specify `"version": "20.0.1.0.0"`.
2. **ORM Compatibility**: Respect Odoo 20 API patterns (Python 3.12+, new OWL frontend components, updated web client layouts).

---

## 5. Deployment & CI/CD Operations (Portainer Git Stack)
1. **No Direct VPS Terminal Access**:
   - Production operations on the VPS do not require terminal or SSH interaction.
   - The VPS runs Docker + Portainer, where the production stack is linked directly to the GitHub repository (`https://github.com/Vexter-Soft/odoo20.vextersoft.com.git`).
2. **Git-Centric Promotion Workflow**:
   - All code, module, and compose changes must be validated locally via `docker-compose.yml`.
   - Verified changes are committed and pushed to `origin/main`.
   - Redeployment is executed via Portainer's **Pull and redeploy** UI button.

---

## 6. Remote Inspection & Automation Standards
1. **Alamia OdooBridge as Canonical MCP Gateway**:
   - AI agent operations (model/module inspection, reading, creating, and updating records such as `project.project` and `project.task`) on `odoo20.vextersoft.com` use the repository-local **Alamia OdooBridge** (`packages/alamia-odoobridge`) wired over `stdio` as `odoo20-bridge`.
   - `ODOO_ADAPTER=auto` prefers Odoo 20's native External JSON-2 API (with Bearer API key) and falls back cleanly to XML-RPC.
   - `scripts/odoo_query.py` remains available as a lightweight XML-RPC CLI fallback (`version`, `modules`, `update-list`).
2. **Project Boundaries & Secret Handling**:
   - Keep this repository's copy of `packages/alamia-odoobridge` decoupled from `e:\myapps\odoo-mcp` (which targets Odoo 19). Do not run `pip install -e` globally against this copy; invoke it with `PYTHONPATH` pointing to this repo's `src/`.
   - Store `ODOO_USERNAME` and `ODOO_PASSWORD` (API key) exclusively in the gitignored `.env` file, never in `mcp_config.json` or committed files.

---

## 7. Company & Brand Isolation Policy (Mandatory)
1. **Authorized Group Entities Only**:
   - `odoo20.vextersoft.com` hosts internal operations solely for **Shoaib Khan's group companies**: **Vexter Soft**, **IZOC**, **Silver Ant Marketing**, **Next Grade Systems**, and future approved group subsidiaries.
2. **Strict Exclusion of Personal Brands**:
   - Projects, tasks, billing, or wording belonging to Ali's personal/independent brands (`Alamia`, `Alamia Soft`, `Alamia AI`, `360Workflows`, etc.) must **never** be logged, synced, or written into `odoo20.vextersoft.com`.
   - Always refer to the MCP bridge in executive-facing Odoo records neutrally as the **Odoo 20 MCP Integration Bridge**.
