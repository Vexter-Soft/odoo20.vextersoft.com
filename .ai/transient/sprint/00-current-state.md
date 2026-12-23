# Current State: Odoo 20 Demo Deployment & Addons Integration

## Active Sprint Focus
- Integration, testing, and documentation of two Stratos custom addons:
  1. `stratos_crm_rfp` (`20.0.1.1.0`)
  2. `stratos_social` (`20.0.1.2.0`)
- Validated via local Docker environment on `http://localhost:8020` before VPS rollout.
- Verified test coverage and automated pass rate.
- Ready for GitHub push and subsequent deployment to `odoo20.vextersoft.com`.

---

## Verification Status

### Automated Module Tests
- Executed inside container via Odoo test runner:
  ```bash
  docker-compose run --rm web odoo -d odoo20_test -i crm,stratos_crm_rfp,stratos_social --test-enable --stop-after-init --test-tags /stratos_crm_rfp,/stratos_social
  ```
- **Results**:
  - `stratos_crm_rfp`: 16 tests executed in 1.16s (1449 queries) -> **0 errors, 0 failures**
  - `stratos_social`: 38 tests executed in 11.37s (1130 queries) -> **0 errors, 0 failures**
  - `web` core integration: 6 tests executed in 0.01s (14 queries) -> **0 errors, 0 failures**
  - **Overall**: **0 failed, 0 error(s) of 46 tests passed successfully**.

### Local Live Endpoint
- **URL**: `http://localhost:8020`
- **Response**: `HTTP/1.1 303 SEE OTHER` -> `/odoo`
- **Server Header**: `odoo/20.0 python-h11/0.14.0 CPython/3.12.3`
- **State**: Running and healthy via `odoo20-local-web` and `odoo20-local-db`.

### Production Deployment Spec (`odoo20.vextersoft.com`)
- Target: `docker-compose-prod.yml` updated with Dockerfile build context.
- Ingress: Cloudflare Tunnel via `vextersoft-tunnel-egress` network.

### MCP Integration Status (Odoo 20 MCP Bridge)
- **Package**: `packages/alamia-odoobridge/` (`v0.1.2`) with Odoo 20 `has_access` JSON-2 compatibility + 404 fallback, `X-Odoo-Database` probe header, and CLI `--env-file` support.
- **Wiring**: Connected live in Antigravity as `odoo20-bridge` (`stdio` transport, `ODOO_URL=https://odoo20.vextersoft.com`, `ODOO_DB=odoo20`, `auth_mechanism=bearer_api_key`, `BRIDGE_EXECUTION_POLICY=controlled_writes`, `BRIDGE_ALLOW_UNLINK=false`).
- **Live Company & Data State**: Company ID `1` renamed to **Vexter Soft** (`PKR`). **Zero dummy accounting rows** (`account.move` count = `0`); `$` figures visible on Odoo's built-in `spreadsheet_dashboard` are Odoo's static empty-state Sample Data overlay.
- **Brand Isolation**: Only Shoaib's group companies (`Vexter Soft`, `IZOC`, `Silver Ant Marketing`, `Next Grade Systems`, etc.) may be logged here. Personal/independent brands (`Alamia`, `Alamia Soft`, `Alamia AI`, `360Workflows`, etc.) are strictly excluded.

### Executive System Rollout
- **Phase 1 (Live)**: Shoaib Khan (`Chairman`, ID `5`), Ali Raza (`Software Development Manager`, ID `7`), 2 active Vexter Soft projects (`Odoo 20 Internal ERP & Addons`, `ZelixVet IDEXX Integration`), milestones, tasks, and executive updates live. Core operational apps queued/installed (`hr`, `hr_expense`, `hr_timesheet`, `sale_management`, `purchase`, and spreadsheet dashboards).
- **Phase 2 (Built locally, ready to deploy)**: `addons/vexter_executive_hub_20.0.1.0.0/vexter_executive_hub` providing the multi-company **Executive Command Center** with real-time zero-dummy KPIs, company filter pills, live project updates feed, and 1-click `+ Assign Task` delegation.

---

## Completed Tasks
1. Configured `.gitignore`, `.env.example`, and `.env`.
2. Created local development Docker stack `docker-compose.yml` with port `8020:8069`.
3. Updated `docker-compose-prod.yml` to build custom addons via `Dockerfile`.
4. Executed Odoo 20 automated test suite for `stratos_crm_rfp` and `stratos_social` (46 tests passed).
5. Integrated `packages/alamia-odoobridge` for Odoo 20 and connected live via JSON-2 Bearer API.
6. Set up **Vexter Soft** projects, milestones, tasks, executive updates, and **Ali Raza** + **Shoaib Khan** (`Chairman`) profiles.
7. Built and verified `vexter_executive_hub` (`v20.0.1.0.0`) custom Executive Command Center addon.
8. Documented strict group-company vs. personal-brand isolation rules.

---

## Next Steps
- Push verified commits (`packages/alamia-odoobridge`, `vexter_executive_hub`, `Dockerfile`, `.ai/`) to GitHub and click **Pull and redeploy** in Portainer.
- Install **Executive Command Center** (`vexter_executive_hub`) in Odoo Apps and set it as Shoaib Khan's default **Home Action**.
- Phase 3: Add sister companies (`IZOC`, `Silver Ant Marketing`, `Next Grade Systems`), onboard Rabia Aqeel and department leads, and configure SMTP + automated backups.
