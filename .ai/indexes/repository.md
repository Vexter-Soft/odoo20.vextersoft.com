# Repository Map

## Project Root Directory (`e:\myapps\odoo20.vextersoft.com`)

- **`Dockerfile`**:
  - Image definition extending `odoo:20.0`. Copies `stratos_crm_rfp` and `stratos_social` into `/mnt/extra-addons` with `odoo:odoo` permissions, ensuring reliable Portainer Git Stack builds.

- **`docker-compose-prod.yml`**:
  - Declarative service definitions for the live production/demo stack on `odoo20.vextersoft.com`.
  - Configures `odoo20-db` (PostgreSQL 16 Alpine) and `odoo20-web` (built from `Dockerfile`).
  - Connects to `vextersoft-tunnel-egress` external network with no host ports exposed.

- **`docker-compose.yml`**:
  - Standalone local Docker development stack with exposed port `8020:8069`.
  - Used for local pre-deployment validation, addon unit testing, and UI sanity verification.

- **`.env.example`**:
  - Template environment file defining required secrets (`ODOO20_DB_PASSWORD`), port overrides, and Alamia OdooBridge connection settings (`ODOO_URL`, `ODOO_DB`, `ODOO_USERNAME`, `ODOO_PASSWORD`, `ODOO_ADAPTER`, `BRIDGE_*`).

- **`.gitignore`**:
  - Excludes active `.env` secret files, Python caches, dumps, and OS logs.

- **`packages/alamia-odoobridge/`**:
  - Copied and adapted **Alamia OdooBridge** (`v0.1.2`) MCP gateway providing 10 guarded ERP tools (`odoo_status`, `odoo_list_models`, `odoo_get_model_fields`, `odoo_search_read`, `odoo_read_records`, `odoo_create_record`, `odoo_write_record`, `odoo_unlink_record`, `odoo_execute_method`, `odoo_list_modules`).
  - Dual Odoo adapters (`json2.py` updated for Odoo 20 `has_access` with 404 fallback to `check_access_rights`, plus `xmlrpc.py`) with `AUTO` capability probing and `X-Odoo-Database` header support.
  - CLI (`cli.py`) supports `--transport stdio|sse|streamable-http` and `--env-file`.
  - Wired into Antigravity as `odoo20-bridge` (`stdio` transport) targeting `https://odoo20.vextersoft.com` (`ODOO_DB=odoo20`).

- **`scripts/odoo_query.py`**:
  - Lightweight standalone XML-RPC CLI fallback (`version`, `modules`, `update-list`).

- **`addons/`**:
  - **`stratos_crm_rfp_20.0.1.1.0/stratos_crm_rfp/`**:
    - `models/`: `crm_lead.py` (RFP fields, status logic, submission dates), `res_config_settings.py`.
    - `views/`: `crm_lead_views.xml` (RFP tab, kanban badges, filters), `res_config_settings_views.xml`.
    - `data/`: `rfp_data.xml`, `ir_cron_data.xml` (automated deadline activities).
    - `static/src/dashboard/`: Custom OWL JavaScript dashboard component, XML templates, and SCSS styling.
    - `tests/`: `test_rfp.py` (comprehensive flow, deadline, and activity tests).
  - **`stratos_social_20.0.1.2.0/stratos_social/`**:
    - `models/`: `social_account.py`, `social_post.py`, `social_live_post.py`, `meta_api.py`, `google_api.py`, `tiktok_api.py`.
    - `controllers/`: OAuth authentication callbacks for Meta, Google, and TikTok.
    - `wizard/`: `social_token_wizard.py` for direct access token input.
    - `views/`: Social account, post, settings, and menu views.
    - `security/`: `stratos_social_security.xml`, `ir.access.csv`.
    - `tests/`: `test_social_post.py`, `test_tiktok.py`, `test_youtube.py`.
  - **`vexter_executive_hub_20.0.1.0.0/vexter_executive_hub/`**:
    - `models/executive_hub.py`: AbstractModel `vexter.executive.hub` computing live multi-company KPIs, project portfolio, updates feed, real-currency finance summary (zero sample/dummy data), and 1-click Chairman task delegation (`create_chairman_task`).
    - `static/src/dashboard/`: OWL 2 `ExecutiveDashboard` component, XML template, and SCSS styling.
    - `views/executive_hub_views.xml`: Top-level `Executive Hub` menu and `vexter_executive_hub.dashboard` client action.
    - `tests/test_executive_hub.py`: Clean-slate finance, multi-company filtering, portfolio/update excerpts, and Chairman task delegation tests.

- **`.agents/`**:
  - `AGENTS.md`: Foundational AI instructions, defining the AI bootstrap read sequence and documentation ownership rules.

- **`.ai/`**:
  - Canonical knowledge base preserving architectural intent, repository indexing, operational standards, and transient sprint states.
  - **`README.md`**: Master index and AI bootstrap sequence.
  - **`permanent/`**:
    - `architecture/01-system-architecture.md`: System topography, addon mounting model, network isolation, persistence, and health checks.
    - `standards/01-coding-standards.md`: Operational, container, and configuration standards.
    - `glossary/01-terms.md`: Core terminology and architectural concepts.
  - **`indexes/`**:
    - `repository.md`: This file; structural map of code and configuration assets.
    - `dependency-map.md`: Mermaid relationship graph of infrastructure components.
  - **`transient/`**:
    - `sprint/00-current-state.md`: Live system status, active capabilities, endpoint health, and immediate objectives.
    - `handoffs/`: Chat session milestones and state transitions.
