# VentureForge AI

> **Enterprise Startup Blueprint Generator** — Powered by IBM Granite LLM & watsonx.ai
>
> IBM SkillsBuild AICTE 2026 · Problem Statement 20

[![CI/CD](https://github.com/your-org/ventureforge-ai/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/your-org/ventureforge-ai/actions)
[![Python](https://img.shields.io/badge/Python-3.11+-blue)](https://python.org)
[![IBM watsonx](https://img.shields.io/badge/IBM-watsonx.ai-0f62fe)](https://www.ibm.com/watsonx)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

---

## What is VentureForge AI?

VentureForge AI transforms a founder's raw startup idea into a **comprehensive business blueprint** in minutes using a multi-agent AI architecture. Five specialized IBM Granite-powered agents work in parallel — each an expert in their domain — to produce:

| Output | Details |
|---|---|
| 🔬 **Market Intelligence** | TAM/SAM/SOM, competitor matrix, customer persona |
| 🏗️ **Business Model Canvas** | 9-block BMC, revenue model, pricing tiers |
| 💰 **Financial Model** | 3-year P&L, unit economics, funding recommendation |
| ⚖️ **Legal & Risk Analysis** | Entity structure, regulatory risks, IP checklist |
| 🎤 **Investor Pitch Deck** | 10-slide narrative, executive summary, investor Q&A prep |

Every output includes **Explainable AI (XAI)** metadata — sources cited, reasoning steps, and assumptions made — so founders can understand exactly why the AI said what it said.

---

## Architecture Overview

```
React SPA (Vite + TypeScript + TailwindCSS)
    │
    │  REST + Server-Sent Events (SSE)
    ▼
FastAPI Backend (Python 3.11)
    │  IBM App ID JWT auth · Redis rate limiting
    ▼
LangGraph OrchestratorAgent
    ├── MarketIntelAgent  ─── RAG: market_reports + competitor_profiles
    ├── BusinessModelAgent ── RAG: startup_playbooks
    ├── FinancialModelAgent ─ RAG: financial_benchmarks
    ├── LegalRiskAgent ────── RAG: legal_regulatory
    └── PitchWriterAgent ──── RAG: pitch_examples (runs last, depends on all above)
    │
    ▼
Data & AI Layer
    IBM watsonx.ai (Granite 13B)  ← LLM inference + embeddings
    Milvus Vector DB               ← 2-stage RAG (ANN + MMR re-ranking)
    IBM Cloudant                   ← Project & user persistence
    Redis                          ← Conversation memory + rate limiting
    IBM Cloud Object Storage       ← Knowledge base + blueprint exports
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| **LLM** | IBM Granite 13B Chat v2 (via watsonx.ai) |
| **Embeddings** | IBM Slate 125M English RTRVR |
| **Agent Framework** | LangGraph (StateGraph with fan-in dependency ordering) |
| **Vector DB** | Milvus (HNSW index, cosine similarity, MMR re-ranking) |
| **API** | FastAPI + uvicorn (async, SSE via sse-starlette) |
| **Auth** | IBM App ID (OIDC / OAuth2 JWT) |
| **Long-term Memory** | IBM Cloudant (NoSQL) |
| **Session Memory** | Redis (sliding window + Granite summarizer) |
| **Object Storage** | IBM Cloud Object Storage (S3-compatible) |
| **Frontend** | React 18 + Vite + TypeScript + TailwindCSS |
| **Charts** | Recharts |
| **Containerization** | Docker multi-stage + IBM Code Engine |
| **CI/CD** | GitHub Actions → IBM Container Registry → IBM Code Engine |

---

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 20+
- Docker + Docker Compose
- IBM Cloud account with: watsonx.ai, Cloudant, COS, App ID services provisioned

### 1. Clone and configure

```bash
git clone https://github.com/your-org/ventureforge-ai.git
cd ventureforge-ai
cp .env.example .env
# Fill in IBM API keys in .env
```

### 2. Start local infrastructure

```bash
docker compose up -d
# Starts: Milvus (etcd + minio + standalone) + Redis
```

### 3. Install Python dependencies

```bash
pip install poetry
poetry install
```

### 4. Seed the knowledge base

```bash
python -m ingestion.seed_knowledge_base
# Ingests all 6 corpus categories into Milvus
```

### 5. Start the backend API

```bash
uvicorn backend.main:app --reload --port 8000
# API docs: http://localhost:8000/docs
```

### 6. Start the frontend

```bash
cd frontend
npm install
npm run dev
# Frontend: http://localhost:5173
```

---

## Project Structure

```
ventureforge-ai/
├── backend/
│   ├── agents/           ← 5 sub-agents + LangGraph orchestrator + base class
│   ├── api/              ← FastAPI routes, middleware (auth, rate-limit), schemas
│   ├── db/               ← Cloudant, Milvus, Redis, COS clients
│   ├── llm/              ← IBM watsonx.ai client + 6 agent prompts
│   ├── memory/           ← 3-tier memory (working/session/project)
│   ├── rag/              ← Ingestion, embedding, retriever (MMR), pipeline
│   ├── tools/            ← 7 tools: RAG, calculator, chart, memory, formatter, XAI, web search
│   └── utils/            ← Logging, telemetry, validators
├── frontend/
│   └── src/
│       ├── components/   ← XAIPanel, ProgressTracker, ChatInterface, Blueprint sections, Charts
│       ├── context/      ← AuthContext (IBM App ID)
│       ├── hooks/        ← useGenerate (SSE), useChat (SSE)
│       ├── pages/        ← LoginPage, HomePage, ProjectDashboard, BlueprintViewer
│       ├── services/     ← Typed API client + SSE stream helpers
│       └── types/        ← Shared TypeScript interfaces
├── ingestion/
│   ├── knowledge_base/   ← 6 curated corpus directories (seed documents)
│   └── seed_knowledge_base.py
├── deployment/
│   ├── Dockerfile.backend    ← Multi-stage Python image (non-root)
│   ├── Dockerfile.frontend   ← Multi-stage nginx static image
│   ├── nginx.conf            ← SPA routing + gzip + security headers
│   └── ibm-cloud/            ← IBM Code Engine deployment YAML
├── tests/
│   ├── unit/             ← 34 unit tests (no real API calls)
│   ├── integration/      ← Orchestrator end-to-end test (mocked LLM)
│   └── fixtures/         ← Sample idea + expected output shapes
├── .github/workflows/    ← CI/CD: test → build → push → deploy
├── docker-compose.yml    ← Local dev infra
├── docker-compose.prod.yml ← Production override
└── pyproject.toml
```

---

## API Reference (Quick)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/health` | Basic health |
| `GET` | `/api/v1/health/detailed` | All 5 dependency checks |
| `GET` | `/api/v1/projects` | List projects |
| `POST` | `/api/v1/projects` | Create project |
| `GET/PUT/DEL` | `/api/v1/projects/{id}` | Get / update / archive |
| **`POST`** | **`/api/v1/projects/{id}/generate`** | **SSE: run all 5 agents** |
| `GET` | `/api/v1/projects/{id}/blueprints/latest` | Latest blueprint |
| `GET` | `/api/v1/projects/{id}/blueprints/{v}` | Specific version |
| `GET` | `/api/v1/projects/{id}/blueprints/export` | COS download URL |
| `GET` | `/api/v1/projects/{id}/blueprints/{v}/explain/{section}` | XAI metadata |
| **`POST`** | **`/api/v1/projects/{id}/chat`** | **SSE: conversational refinement** |

Full interactive docs: `http://localhost:8000/docs`

---

## Running Tests

```bash
# Backend unit tests (no IBM credentials needed)
python -m pytest tests/unit/ -v

# With coverage report
python -m pytest tests/unit/ --cov=backend --cov-report=html

# Frontend tests
cd frontend && npm test
```

---

## Deployment to IBM Cloud

### Required GitHub Secrets

| Secret | Description |
|---|---|
| `IBM_CLOUD_API_KEY` | IBM Cloud IAM API key |
| `WATSONX_API_KEY` | watsonx.ai API key |
| `WATSONX_PROJECT_ID` | watsonx.ai project ID |
| `CLOUDANT_URL` | IBM Cloudant URL |
| `CLOUDANT_APIKEY` | IBM Cloudant API key |
| `COS_API_KEY` | IBM COS API key |
| `COS_INSTANCE_CRN` | IBM COS instance CRN |
| `REDIS_URL` | Redis connection URL |
| `APPID_ISSUER` | IBM App ID OIDC issuer |
| `APPID_JWKS_URI` | IBM App ID JWKS endpoint |
| `APPID_CLIENT_ID` | IBM App ID client ID |
| `VITE_API_URL` | Backend API URL for frontend build |

### Manual deployment

```bash
# Login
ibmcloud login --apikey $IBM_CLOUD_API_KEY -r us-south
ibmcloud ce project select --name ventureforge-ai-prod

# Build + push
docker build -f deployment/Dockerfile.backend -t us.icr.io/ventureforge/backend:latest .
ibmcloud cr login
docker push us.icr.io/ventureforge/backend:latest

# Deploy
ibmcloud ce application update --name ventureforge-backend \
  --image us.icr.io/ventureforge/backend:latest
```

---

## IBM Cloud Lite Tier Usage

| Service | Limit | VentureForge Usage |
|---|---|---|
| IBM watsonx.ai | 50K tokens/month | Granite LLM + Slate embeddings |
| IBM Cloudant | 1 GB, 20 reads/sec | User + project + agent run documents |
| IBM Cloud Object Storage | 25 GB | Knowledge base + blueprint exports |
| IBM App ID | 1,000 events/month | JWT authentication |
| IBM Code Engine | 400 vCPU-s/month | Backend + frontend containers |

---

## Explainable AI

Every blueprint section includes `xai_metadata`:

```json
{
  "agent": "MarketIntelAgent",
  "model": "ibm/granite-13b-chat-v2",
  "reasoning_steps": ["Retrieved 5 market chunks", "Applied TAM/SAM/SOM framework"],
  "sources": [{ "document": "India SaaS 2024", "relevance_score": 0.91, "excerpt": "..." }],
  "assumptions": ["18% CAGR based on retrieved benchmarks"],
  "confidence_level": "high",
  "disclaimer": "AI-generated — validate with domain experts"
}
```

The frontend exposes this via collapsible **"Why did AI say this?"** panels on every section.

---

## License

MIT License — see [LICENSE](LICENSE)

---

*Built for IBM SkillsBuild AICTE 2026 · Problem Statement 20 · Startup Blueprint Generator Agent*
