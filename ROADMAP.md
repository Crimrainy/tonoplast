# Tonoplast Product & Engineering Roadmap

**Tonoplast** is an open-core deterministic supply chain and commercial reconciliation engine powered by embedded **DuckDB** columnar SQL, Python harmonization UDFs, and a human-in-the-loop cryptographic audit trail.

Our guiding architectural principle is **deterministic-edge reconciliation** (*never invent numbers*): document extraction and column auto-mapping feed strict **Pydantic** schemas and **DuckDB SQL** rule packs, with human approval gates and verifiable exports.

---

## Released — `v0.1.0` (Current Baseline)

- **Embedded DuckDB Analytical Engine**: Columnar SQL DDL & analytical views (`vw_inventory_true_atp`, `vw_asn_harmonized_lineage`, `vw_bom_line_starvation_risk`, `vw_financial_roi_summary`, `vw_triage_dispatch_queue`).
- **SKU, UOM & Date Harmonization**: Pack/weight UOM conversions (`BOX_100`, `BAG_250`, `MT` ↔ `KG` ↔ `EA`), Jaro-Winkler + n-gram SKU matching with revision/transposition guards, and multi-format date disambiguation.
- **CSV & Excel Auto-Mapping Ingestion**: Header alias mapping and schema validation across 8 operational tables via UI and REST API.
- **True ATP & Multi-Level Recursive BOM Risk**: Separates phantom warehouse stock and quality holds from pickable ATP, and traces deficits across arbitrary BOM depths (`WITH RECURSIVE`).
- **Cockpit UI, REST API & Audit Chain**: 6-tab Streamlit Cockpit (`:8501`), FastAPI + Swagger `/docs` (`:8000`), and SHA-256 tamper-evident planner override ledger.
- **Open Core Plugin Hooks**: `ConnectorPlugin`, `AuthProvider`, `NotificationSink`, `TenantContext`, and `PluginRegistry` (`tonoplast.plugins` entry points).
- **Packaging & CI**: Installable `tonoplast` Python package (`src/tonoplast/`), single-container Docker Compose deployment, GitHub Actions CI, and 25 automated tests.

---

## Phase 1 — Core Engine Foundations (`v0.2.0`)

Before expanding into vertical financial packs, harden the shared Community core for zero-friction production pilots and multi-pack extensibility:

- **Clean Empty-Workspace Startup vs. Demo Mode**
  - Add an explicit `TONOPLAST_DEMO_MODE` toggle so real deployments boot with clean empty tables and downloadable blank `.csv`/`.xlsx` templates instead of auto-generating synthetic demo rows.
  - Harden all UI tabs and API endpoints against empty datasets.
- **Multi-Currency, Locale & Dynamic Telemetry**
  - Wire `WorkspaceConfig` (`currency_code`, `currency_symbol`, `number_format` for `K/M/B` vs. `L/Cr`, and `timezone`) end-to-end across SQL views, Plotly charts, KPI cards, and API responses.
  - Replace static demo labels with live metrics computed from active tables.
- **Git-Versioned YAML Rule Packs & Reason-Code Taxonomies**
  - Externalize thresholds, tariff rules, column-alias profiles, and mismatch reason codes into Git-versioned YAML rule packs backed by automated regression tests.
- **Optional Bounded Document Extraction (`pip install tonoplast[pdf]`)**
  - Add a pluggable local-first PDF/table parser (**PyMuPDF** + optional **MIT IBM Docling**) outputting strict **Pydantic v2** schemas with source/page citations and zero LLM arithmetic.
- **API Security, Concurrency & Privacy Hygiene**
  - Add optional API key / Bearer token auth, configurable CORS, upload size limits, and request rate limiting to `FastAPI`.
  - Automatically load `tonoplast.plugins` entry points on startup and pass `TenantContext` through API/engine calls.
  - Add an optional ingestion PII-scrubbing/hashing hook (masking personal phone/address columns before storage) and run Docker as a non-root user.

---

## Phase 2 — Vertical Expansion Packs (`v0.3.0` – `v0.4.0`)

Built on top of the Phase 1 Core Engine, Tonoplast supports two complementary vertical packs focused on **verifiable cash defense and trapped-cash recovery** without requiring upfront ERP credentials:

### Track A — Manufacturing Supply Chain & Procurement Cash Defense
Extends Tonoplast from operational shortage risk into pre-payment procurement and finance defense:

- **3-Way AP Reconciliation (`PO ↔ ASN/GRN ↔ Supplier Invoice`)**: Flag unit-price overcharges (`RATE_ABOVE_PO`), quantity over-billing (`INVOICE_EXCEEDS_GRN`), duplicate bills, and short-deliveries before accounts payable releases payment.
- **Multi-Vendor Dirty Quote / RFQ Normalizer**: Normalize messy supplier quotes (PDFs, Excel sheets, tabular exports) with conflicting UOMs, freight, and tax lines into side-by-side landed-cost comparison matrices.
- **1-Click Audit & Dispute Pack Export**: Generate executive discrepancy workbooks (`.xlsx`), printable discrepancy PDFs, and evidence ZIP bundles ready for vendor resolution.
- **Accounting & Freight Exports**: Export balanced **TallyPrime XML** vouchers / Debit-Credit Notes and Zoho Books CSVs, plus transporter freight rate-card audit checks.

### Track B — Quick-Commerce & Marketplace Deduction Reconciliation Pack
Adapts Tonoplast's core SKU/UOM normalization, fuzzy alias matching, and DuckDB reconciliation engine into a dedicated **Quick-Commerce 4-Way Reconciliation Pack** (`Blinkit`, `Zepto`, `Swiggy Instamart`, expanding to Modern Trade & 1P Marketplaces):

- **Channel Parsers & 4-Way Matching (`PO ↔ Dispatched Invoice ↔ GRN ↔ Payout / Debit Note`)**: Reconcile seller-exported POs, invoices, dark-store GRNs, debit notes, and payout sheets with zero portal-credential dependency.
- **Deterministic Deduction Taxonomy**: Classify discrepancies into actionable reason codes (`SHORT_NOT_IN_GRN`, `RATE_BELOW_PO`, `PENALTY_STACKED`, `AD_NETTED_IN_COMM`, `EXPIRY_DISPUTE`, `UNEXPLAINED_SHORT`) while separating ad-spend tax invoices from product deductions.
- **Dispute Window & Recovery Lifecycle Tracking**: Track claims across `Identified → Submitted → Approved → Bank Credited` with dispute-deadline countdown alerts (e.g., 30-day platform claim windows).
- **CLI & 48-Hour Audit Workflow (`tonoplast audit`)**: Run local batch reconciliation from CLI or upload portal to output channel-formatted dispute ZIP packs, discrepancy ledgers, and accounting credit-note exports.

---

## Phase 3 — Commercial Tiers (`v0.5.0+` · Separate Private Repositories)

Tonoplast follows a clean Open Core split—external commercial packages extend Community via `tonoplast.plugins` entry points without forking the core engine:

### Tonoplast Enterprise *(Private Commercial Repo)*
- **ERP & Accounting Connectors**: Automated connectors for SAP, Oracle, NetSuite, and local accounting sync agents.
- **EDI Integration**: Native X12 (`850`, `856`, `810`) and EDIFACT ingestion and validation.
- **Multi-Plant & Multi-Tenant Management**: PostgreSQL storage backend with Row-Level Security (RLS) isolating plants and organizations.
- **Enterprise Security & Governance**: SSO (`SAML` / `OIDC`), fine-grained RBAC, multi-step durable approval workflows, and compliance audit exports.
- **Alerting & Escalation**: Real-time Slack, Microsoft Teams, PagerDuty, and email/webhook escalation sinks.

### Tonoplast Cloud *(Private Infra Repo — Optional Managed SaaS)*
- **Managed Multi-Tenant Hosting**: Isolated tenant workspaces, encrypted object storage for audit bundles, and managed PostgreSQL.
- **Operational Reliability**: Automated backups, retention/auto-purge policies, centralized Prometheus/OpenTelemetry observability, and zero-downtime managed upgrades.

---

## How to Get Involved

- Explore the architecture in [README.md](README.md) and setup instructions in [docs/run-guide.md](docs/run-guide.md).
- Request features, vertical rule packs, or ERP/channel formats via GitHub Issues.
- Review [CONTRIBUTING.md](CONTRIBUTING.md) if you want to contribute parsers, UOM rules, or tests.
