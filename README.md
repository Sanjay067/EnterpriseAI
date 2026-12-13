# GovRAG — Governed RAG & Heterogeneous Memory Platform

> **Enterprise-grade, cryptographically audited Retrieval-Augmented Generation & Multi-Plane Memory with Pre-Authorization Gates and PostgreSQL Row-Level Security (RLS).**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python: 3.12+](https://img.shields.io/badge/Python-3.12%2B-brightgreen.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688.svg)](https://fastapi.tiangolo.com)
[![React: TypeScript](https://img.shields.io/badge/Frontend-React%20%2B%20TypeScript-blue.svg)](https://react.dev)
[![Compliance: FDA 21 CFR Part 11](https://img.shields.io/badge/Compliance-FDA%2021%20CFR%20Part%2011-emerald.svg)](https://www.fda.gov)

---

## Overview

**GovRAG** is engineered for high-consequence, regulated enterprise environments (Life Sciences, Healthcare, Academic Governance, Financial Services, and Defense) where unconstrained LLM retrieval is unacceptable.

Traditional RAG systems filter data post-retrieval, risking unauthorized leakage, prompt injection vectors, and compliance failures. **GovRAG enforces pre-authorization gates at the database layer** using PostgreSQL Row-Level Security (RLS), cryptographic access tokens, 4-Eyes operational approvals, and an immutable SHA-256 hash-chained audit ledger.

```
       ┌───────────────────────────────────────────────────────────┐
       │             Client Console (React + TypeScript)           │
       │  Ingestion Studio │ Approvals │ Query Studio │ Audit Log  │
       └─────────────────────────────┬─────────────────────────────┘
                                     │ JSON API + Dual-Key RBAC
       ┌─────────────────────────────▼─────────────────────────────┐
       │             Server Gateway (FastAPI + Pydantic)           │
       │   Pre-Authorization Gate  │  Policy Oracle (I1-I12)       │
       │   Semantic Chunker        │  Provenance Tracking          │
       └─────────────────────────────┬─────────────────────────────┘
                                     │ SET LOCAL app.current_user_id
       ┌─────────────────────────────▼─────────────────────────────┐
       │            PostgreSQL 16 + pgvector + RLS Enclave         │
       │  ├── Plane 1: Document Storage (Semantic pgvector Chunks) │
       │  ├── Plane 2: Structured Records (JSONB + GIN Indexes)    │
       │  ├── Plane 3: Transaction Logs (Append-Only Events)       │
       │  └── Ledger : SHA-256 Merkle Hash Chain Audit Trail       │
       └───────────────────────────────────────────────────────────┘
```

---

## ✨ Core Architectural Pillars

### 1. Zero-Trust Dual-Key RBAC & Pre-Authorization
- Every institutional role carries an administrator-provisioned **Cryptographic Role Access Key** alongside account credentials.
- Retrieval queries evaluate role grants **before** vector similarity searches execute—preventing cross-tenant or unauthorized chunk exposure.

### 2. 3-Plane Heterogeneous Storage
- **Plane 1 (Unstructured Documents)**: Multi-page SOPs, policy guidelines, and PDFs processed with semantic paragraph-boundary sliding windows and `pgvector` embeddings.
- **Plane 2 (Structured Records)**: Entity attributes, metadata, and tables queryable via high-performance JSONB and GIN indexes.
- **Plane 3 (Append-Only Transaction Logs)**: Audit events, operational timestamps, and lifecycle transactions.

### 3. Four-Eyes Principle & Version Amendments (Invariant I5)
- Document edits create immutable versions ($v2, v3, \dots$) linked to their ancestor (`base_block_id`).
- Modifying documents automatically puts versions into a quarantine state awaiting review.
- **Invariant I5 (Separation of Duties)** strictly prohibits submission authors from approving their own amendments.

### 4. FDA 21 CFR Part 11 Electronic Signatures
- Approvals mandate signer re-authentication, explicit statutory meaning selection (21 CFR §11.50), justification comments, and cryptographic digest locking.

### 5. Tamper-Evident SHA-256 Audit Ledger
- Every query, denial, write, and approval is recorded to a hash-chained Merkle log ($H_i = \text{SHA-256}(H_{i-1} \parallel E_i)$).
- One-click cryptographic integrity verification with instant export to regulatory inspection formats (CSV/JSON).

---

## 📁 Repository Layout

```
OrgAi/
├── server/                     # FastAPI Backend Application
│   ├── api/                    # Route controllers (/admin, /audit, /query, /ingestion, /auth)
│   ├── audit/                  # SHA-256 chain, verification service, and export utilities
│   ├── core/                   # Enclave config, security settings, cryptographic hashing
│   ├── db/                     # SQLAlchemy models, migrations, RLS SQL scripts, functions
│   ├── policy/                 # Pre-auth gate, RBAC oracle, and security invariant engines
│   ├── provenance/             # Document lineage and multi-source synthesis dependencies
│   └── storage/                # Semantic chunking service & heterogeneous store adapters
│
├── client/                     # React + TypeScript Frontend
│   ├── src/
│   │   ├── components/
│   │   │   ├── approvals/      # DiffViewerModal, EsignModal
│   │   │   ├── auth/           # AuthScreen, BootstrapModal
│   │   │   ├── common/         # MarkdownRenderer, Navbar, Sidebar, ToastContainer
│   │   │   ├── kbs/            # IngestionStudioModal, ProvisionKBModal, SubKBExplorerModal
│   │   │   ├── roles/          # CreateRoleModal
│   │   │   └── views/          # OverviewView, KBsView, RolesView, ApprovalsView, AuditView, QueryView
│   │   ├── types/              # Centralized TypeScript interfaces
│   │   ├── App.tsx             # Modular router & application coordinator
│   │   └── index.css           # Curated enterprise design system
│   ├── package.json
│   └── vite.config.ts
│
├── deploy/                     # Deployment configurations
│   ├── Dockerfile.backend      # Python 3.12 FastAPI production container
│   ├── Dockerfile.frontend     # Multi-stage Vite build + Nginx static container
│   └── nginx.conf              # Reverse proxy with SSE streaming & secure headers
│
├── scripts/                    # Maintenance & automation
│   ├── clean_slate.py          # Reset database and reseed enterprise fixture
│   └── seed_demo.py            # Bootstrap baseline demo organizations & roles
│
├── tests/                      # Verification test suite
│   ├── invariants/             # Formal security invariant tests (I1-I12)
│   ├── test_chunking.py        # Semantic chunker & sliding-window boundary tests
│   └── conftest.py
│
├── docker-compose.yml          # Container orchestration (PostgreSQL 16, pgvector, Server, Client)
├── pyproject.toml              # Python package metadata & dependencies
└── Makefile                    # Common build & management tasks
```

---

## 🚀 Quickstart

### Prerequisites
- **Python 3.12+**
- **Node.js 18+ & npm**
- **Docker & Docker Compose** (for PostgreSQL 16 + `pgvector`)

---

### Step 1: Environment Setup

Clone repository and initialize your environment configuration:

```bash
git clone https://github.com/Sanjay067/OrgAi.git
cd OrgAi
# Windows:
copy .env.example .env
# Linux/macOS:
# cp .env.example .env
```

Review `.env` and set your preferred keys (e.g., `DATABASE_URL`, `ENCRYPTION_KEY`, and optional `GROQ_API_KEY` / `GEMINI_API_KEY`).

---

### Step 2: Database & Backend Server

#### 1. Start PostgreSQL with pgvector:
```bash
docker compose up -d db
```

#### 2. Install backend dependencies:
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

pip install -e ".[dev]"
```

#### 3. Run migrations and seed baseline:
```bash
alembic upgrade head
python scripts/seed_demo.py
```

#### 4. Launch FastAPI server:
```bash
uvicorn server.api.main:app --host 0.0.0.0 --port 8000 --reload
```
API Documentation will be live at `http://localhost:8000/docs`.

---

### Step 3: Frontend Client

In a separate terminal:

```bash
cd client
npm install
npm run dev
```

Open your browser at `http://localhost:3000` (Vite dev server; API requests proxy to port 8000).

---

### Full Docker Deployment

To launch the complete unified stack (Database + API Server + Client via Nginx reverse proxy):

```bash
docker compose up --build
```
Access the application at `http://localhost:3000`.

---

## 🔒 Security Invariants (I1 – I12)

GovRAG operates under strict mathematical and operational invariants verified on every build:

| Invariant | Title | Description |
| :--- | :--- | :--- |
| **I1** | **Tenant Isolation** | Users cannot query or mutate data belonging to other organizations. |
| **I2** | **Pre-Authorization Gate** | No vector search or synthesis runs without prior grant verification. |
| **I3** | **Immutable Audit Chain** | All events form an unbroken SHA-256 hash sequence ($H_i = \text{SHA-256}(H_{i-1} \parallel E_i)$). |
| **I4** | **Tamper Detection** | Modifying any past event invalidates the ledger verification hash. |
| **I5** | **Separation of Duties** | Document authors cannot self-approve pending versions (4-Eyes principle). |
| **I6** | **21 CFR Part 11 E-Signature**| Operational releases require re-authentication and legal intent acknowledgment. |
| **I7** | **Version Monotonicity** | Revision numbers monotonically increase with ancestral lineage (`base_version_id`). |
| **I8** | **Zero Cross-KB Leakage** | Evidence retrieval is strictly confined to actively granted repository scopes. |
| **I9** | **Cryptographic Content Hashing** | Stored versions verify against the SHA-256 digest of original raw text. |
| **I10** | **Quarantine Default** | Non-direct writes remain invisible to retrieval until administrative sign-off. |
| **I11** | **Atomic Sub-Store Typing**| Documents, Structured Records, and Logs are strictly segregated. |
| **I12** | **Epoch Roll-forward** | Revoking credentials increments repository epoch, invalidating stale tokens. |

---

## 🧪 Testing

Run invariant and unit tests:

```bash
# Security invariant & endpoint tests
pytest tests/invariants/test_invariants_unit.py tests/invariants/test_api_endpoints.py -v

# Semantic chunker & sliding-window tests
pytest tests/test_chunking.py -v

# Frontend TypeScript check and production bundle
cd client && npm run build
```

---

## 📜 Regulatory Compliance

GovRAG is designed to assist regulated organizations in meeting requirements under:
- **FDA 21 CFR Part 11** (Electronic Records; Electronic Signatures)
- **CDSCO Good Clinical/Manufacturing Practice**
- **EU Annex 11** (Computerised Systems)
- **ISO 9001 / ISO 27001** (Auditability and Access Control)

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).
