# Tonoplast Product & Engineering Roadmap

**Tonoplast** is an open-core deterministic supply chain and commercial reconciliation engine powered by embedded **DuckDB** columnar SQL, Python harmonization UDFs, and a human-in-the-loop cryptographic audit trail.

Our guiding architectural principle is **deterministic-edge reconciliation** (*never invent numbers*): document extraction and column auto-mapping feed strict **Pydantic** schemas and **DuckDB SQL** rule packs, with human approval gates and verifiable exports.

---

## Released — `v0.2.0` (Current Release)

Built on the [`v0.1.0`](https://github.com/tonoplast-labs/tonoplast/releases/tag/v0.1.0) DuckDB baseline, `v0.2.0` delivers production-pilot foundations:

- **Unified Shared Engine & Clean Pilot Startup (`TONOPLAST_DEMO_MODE`)**: Shared UI/API DuckDB state synchronization (`get_shared_client`, `state_version`), `TONOPLAST_DEMO_MODE=false` empty-workspace boot without synthetic demo overwrites, empty-data crash guards, and downloadable blank/sample `.csv` & 8-sheet `.xlsx` starter templates (`GET /api/v1/templates`).
- **Multi-Currency, Locale & Live Metrics**: Configurable `WorkspaceConfig` (`TONOPLAST_CURRENCY_CODE`, `TONOPLAST_CURRENCY_SYMBOL`, `TONOPLAST_TIMEZONE`, `TONOPLAST_NUMBER_FORMAT` across INR `L/Cr` and compact `K/M/B`) with live DuckDB metrics replacing static UI demo labels.
- **1-Click 5-Sheet Reconciliation Pack Export**: `GET /api/v1/export/reconciliation` and Cockpit export buttons generating formatted Excel workbooks (`Executive_Summary`, `ASN_Reconciliation` with `qty_variance`, `True_ATP_&_Phantom_Stock`, `BOM_Starvation_Risks`, `SHA256_Audit_Ledger`).
- **API Guardrails, Plugin Discovery & Hardened Container**: Optional `TONOPLAST_API_KEY` auth, chunked upload limits (`TONOPLAST_MAX_UPLOAD_MB`), `AuthProvider` route enforcement, configurable CORS, automatic `tonoplast.plugins` entry-point loading, and non-root `USER tonoplast` Docker execution.
- **Documentation & Community Foundations**: MkDocs Material site (`docs/`, `llms.txt`, `sitemap.xml`), GitHub Issue/PR forms, problem-first guides, and CI/GHCR container publishing (`ghcr.io/tonoplast-labs/tonoplast`).

---

## Phase 1 (Next Core Milestones) — `v0.2.x`

Remaining core foundations before expanding into vertical financial packs:

- **Git-Versioned YAML Rule Packs & Reason-Code Taxonomies**: Externalize thresholds, tariff rules, column-alias profiles, and mismatch reason codes into Git-versioned YAML rule packs backed by automated regression tests.
- **Optional Bounded Document Extraction (`pip install tonoplast[pdf]`)**: Add a pluggable local-first PDF/table parser (**PyMuPDF** + optional **MIT IBM Docling**) outputting strict **Pydantic v2** schemas with source/page citations and zero LLM arithmetic.
- **Ingestion PII-Scrubbing & Rate Limiting**: Add optional ingestion PII-masking/hashing hooks and configurable API rate limiting for multi-user deployments.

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
