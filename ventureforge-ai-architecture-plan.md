# VentureForge AI — Enterprise Architecture Plan
## IBM SkillsBuild AICTE 2026 | Problem Statement 20: Startup Blueprint Generator Agent

---

## Overview

**Goal:** Design an enterprise-grade Startup Blueprint Generator Agent named VentureForge AI that accepts a founder's idea as input and produces a comprehensive, AI-generated startup blueprint — covering market analysis, business model, financial projections, competitive landscape, go-to-market strategy, and pitch deck narrative.

**Core Stack:**
- IBM Granite LLM (via IBM watsonx.ai)
- IBM watsonx.ai platform (inference, embeddings, model management)
- IBM Cloud Lite services (Object Storage, Cloudant, App ID)
- Multi-Agent Architecture with an Agent Orchestrator
- RAG (Retrieval-Augmented Generation) with a Vector Database
- Conversation Memory + Project Memory
- Explainable AI (XAI) layer

**Scope:** Architecture, system design, agent responsibilities, memory model, RAG pipeline, database schema, folder structure, API design, and deployment — no code implementation in this phase.

**Non-goals:** Mobile app, payment processing, social features, third-party integrations beyond IBM Cloud.

---

## 1. System Architecture

### 1.1 High-Level System Layers

```
┌─────────────────────────────────────────────────────────────────┐
│                        CLIENT LAYER                             │
│              React SPA  /  REST API Clients                     │
└───────────────────────────┬─────────────────────────────────────┘
                            │ HTTPS
┌───────────────────────────▼─────────────────────────────────────┐
│                      API GATEWAY LAYER                          │
│        FastAPI Application Server (Python 3.11+)                │
│        Authentication · Rate Limiting · Request Routing         │
└───────────────────────────┬─────────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────────┐
│                  AGENT ORCHESTRATOR LAYER                       │
│                  OrchestratorAgent (LangGraph)                  │
│  Plans task graph · Dispatches sub-agents · Merges results      │
└──────┬──────────┬──────────┬──────────┬──────────┬─────────────┘
       │          │          │          │          │
  ┌────▼──┐  ┌───▼───┐  ┌───▼───┐  ┌──▼────┐ ┌──▼──────┐
  │Market │  │Biz    │  │Finance│  │Legal  │ │Pitch    │
  │Intel  │  │Model  │  │Model  │  │Risk   │ │Writer   │
  │Agent  │  │Agent  │  │Agent  │  │Agent  │ │Agent    │
  └────┬──┘  └───┬───┘  └───┬───┘  └──┬────┘ └──┬──────┘
       │          │          │          │          │
┌──────▼──────────▼──────────▼──────────▼──────────▼──────────────┐
│                        TOOL LAYER                               │
│  RAG Tool · Web Search Tool · Calculator Tool · Chart Tool      │
│  Memory Tool · Explainability Tool · Document Formatter Tool    │
└──────────────────────┬──────────────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────────────┐
│                     DATA & AI LAYER                             │
│                                                                 │
│  ┌────────────────┐  ┌─────────────────┐  ┌──────────────────┐ │
│  │ IBM watsonx.ai │  │  Vector DB       │  │  IBM Cloudant    │ │
│  │ Granite LLM    │  │  (Milvus/Lite)   │  │  (NoSQL Store)   │ │
│  │ Embeddings API │  │  Knowledge Base  │  │  Project Memory  │ │
│  └────────────────┘  └─────────────────┘  └──────────────────┘ │
│                                                                 │
│  ┌────────────────┐  ┌─────────────────┐                       │
│  │ IBM COS        │  │  Redis (Cache)   │                       │
│  │ Object Storage │  │  Session Memory  │                       │
│  │ Docs & Reports │  │  Conversation    │                       │
│  └────────────────┘  └─────────────────┘                       │
└─────────────────────────────────────────────────────────────────┘
```

### 1.2 Design Decisions

| Decision | Rationale |
|---|---|
| FastAPI as API layer | Async-native Python framework; native OpenAPI docs; minimal overhead; aligns with Python AI ecosystem |
| LangGraph for orchestration | Stateful graph-based agent coordination; built-in checkpointing; cycle support; better than linear chains for multi-agent work |
| IBM Granite LLM | Project requirement; enterprise-grade; optimized for business reasoning; available on watsonx.ai |
| Milvus (Lite for dev, standalone for prod) | Open-source; IBM-compatible; performant ANN search; supports metadata filtering for RAG |
| IBM Cloudant | IBM Cloud Lite tier eligible; JSON document store; suitable for project/conversation state |
| Redis for session memory | Low-latency in-memory store; TTL-based conversation window management |
| IBM COS | IBM Cloud Lite eligible; S3-compatible; stores generated reports, blueprints, uploaded docs |

---

## 2. Agent Orchestrator Design

### 2.1 OrchestratorAgent Responsibilities

The `OrchestratorAgent` is the single entry point for all blueprint generation requests. It is stateful, meaning it maintains a task graph throughout the lifetime of a project session.

**Responsibilities:**
1. **Intent Parsing** — Parse the founder's raw idea into structured intent: industry, stage, geography, target market, unique value proposition
2. **Task Graph Construction** — Dynamically build a directed acyclic graph (DAG) of sub-agent tasks based on what sections the user requests
3. **Dependency Resolution** — Ensure dependent tasks wait (e.g., Pitch Writer must wait for Market Intel + Biz Model results)
4. **Sub-Agent Dispatch** — Invoke each sub-agent with the correct context, tools, and memory references
5. **Result Aggregation** — Merge sub-agent outputs into a unified blueprint document
6. **Explainability Tagging** — Attach reasoning provenance metadata to every section of the output
7. **Error Recovery** — Retry failed sub-agent calls with modified prompts; fall back to simpler completion if RAG fails
8. **Progress Streaming** — Stream status updates back to the API layer (SSE / WebSocket)

### 2.2 Orchestrator State Machine

```
[INIT] → [PARSE_INTENT] → [BUILD_TASK_GRAPH] → [DISPATCH_AGENTS]
                                                      ↓
                                              [COLLECT_RESULTS]
                                                      ↓
                                           [AGGREGATE_BLUEPRINT]
                                                      ↓
                                            [EXPLAIN_REASONING]
                                                      ↓
                                             [PERSIST_PROJECT]
                                                      ↓
                                              [RETURN_OUTPUT]
```

---

## 3. Sub-Agent Responsibilities

Each sub-agent is a focused AI unit with a specific domain, its own system prompt, tool access, and output schema.

### 3.1 MarketIntelAgent

| Attribute | Detail |
|---|---|
| **Domain** | Market research, TAM/SAM/SOM, competitive landscape |
| **Inputs** | Industry, geography, target customer segment, keywords |
| **Outputs** | Market size estimates, competitor matrix, trend analysis, customer persona |
| **Tools** | RAG Tool (market reports corpus), Web Search Tool (optional, news) |
| **LLM Task** | Synthesize retrieved market data into structured insights |
| **XAI Tag** | Cites which RAG chunks informed each market size claim |

### 3.2 BusinessModelAgent

| Attribute | Detail |
|---|---|
| **Domain** | Business model canvas, revenue streams, pricing strategy |
| **Inputs** | Idea summary, market intel output, stage |
| **Outputs** | Business Model Canvas (9 blocks), revenue model, pricing tiers |
| **Tools** | RAG Tool (startup playbooks), Memory Tool (project context) |
| **LLM Task** | Generate a structured BMC and revenue recommendations |
| **XAI Tag** | Explains which frameworks (BMC, Lean Canvas) shaped the output |

### 3.3 FinancialModelAgent

| Attribute | Detail |
|---|---|
| **Domain** | Financial projections, unit economics, funding needs |
| **Inputs** | Revenue model, pricing, market size, geography |
| **Outputs** | 3-year P&L projection, burn rate estimate, break-even analysis, funding ask |
| **Tools** | Calculator Tool (formula execution), RAG Tool (benchmark data) |
| **LLM Task** | Reason over benchmarks and assumptions to produce financial estimates |
| **XAI Tag** | Exposes every assumption used in calculations (CAC, LTV, growth rate) |

### 3.4 LegalRiskAgent

| Attribute | Detail |
|---|---|
| **Domain** | Regulatory landscape, entity structure, IP considerations |
| **Inputs** | Industry, geography, business model |
| **Outputs** | Recommended entity type, key regulatory risks, IP checklist |
| **Tools** | RAG Tool (legal/regulatory corpus), Memory Tool |
| **LLM Task** | Identify jurisdiction-specific risks and structure recommendations |
| **XAI Tag** | Notes which regulatory references (e.g., GDPR, SEBI) informed advice |
| **Disclaimer** | Output is informational; not legal advice — hard-coded in output schema |

### 3.5 PitchWriterAgent

| Attribute | Detail |
|---|---|
| **Domain** | Investor pitch narrative, storytelling, deck structure |
| **Inputs** | All prior agent outputs (market, biz model, financials, legal) |
| **Outputs** | 10-slide pitch deck narrative, executive summary, one-liner |
| **Tools** | Memory Tool (full project context), Document Formatter Tool |
| **LLM Task** | Synthesize all prior work into a compelling investor narrative |
| **XAI Tag** | Maps each pitch slide back to the source agent output that supported it |
| **Dependency** | Must run last — depends on all other agent outputs |

---

## 4. Tool-Calling Architecture

Tools are stateless, reusable functions that agents call via a standardized interface. Every tool call is logged with its inputs, outputs, and latency for observability.

### 4.1 Tool Registry

| Tool Name | Type | Purpose |
|---|---|---|
| `rag_retrieve` | RAG | Semantic search over vector DB; returns top-K chunks with scores |
| `web_search` | External | Fetch recent news/data (SerpAPI or DuckDuckGo); returns snippets |
| `calculator` | Deterministic | Execute financial formulas; returns numeric results |
| `chart_generator` | Utility | Generate chart data structures (for frontend rendering) |
| `memory_read` | Memory | Read project or conversation memory for a session |
| `memory_write` | Memory | Persist agent output to project memory |
| `document_formatter` | Utility | Format final blueprint into structured JSON/Markdown/PDF |
| `explainability_tag` | XAI | Attach source citations and reasoning traces to output sections |

### 4.2 Tool-Call Protocol

Every tool call follows this contract:

```
ToolCall {
  tool_name: string
  agent_id: string
  session_id: string
  inputs: dict
  ---
  outputs: dict
  latency_ms: int
  status: "success" | "error"
  error_message?: string
}
```

**Design Decision:** Tools are not LLM-called via function-calling JSON schema alone. They are wrapped as LangGraph nodes so they appear in the execution graph and their inputs/outputs are captured in the checkpoint store — enabling full replay and debugging.

### 4.3 RAG Tool Deep Dive

```
Query (natural language)
        ↓
  Embedding Model (watsonx.ai embed endpoint)
        ↓
  Vector Search (Milvus ANN, top-K=5)
        ↓
  Metadata Filter (source_type, industry, date_range)
        ↓
  Re-ranking (cross-encoder or MMR for diversity)
        ↓
  Context Assembly (chunks + source metadata)
        ↓
  LLM Augmented Generation (Granite)
        ↓
  Output + Citations Array
```

**Design Decision:** A two-stage retrieval (ANN → re-rank) is used because embedding similarity alone can return redundant chunks. MMR (Maximal Marginal Relevance) ensures retrieved chunks are both relevant and diverse, which is critical for market research tasks.

---

## 5. Memory Architecture

VentureForge AI uses a three-tier memory model, mirroring how human experts work.

### 5.1 Memory Tiers

```
┌─────────────────────────────────────────────────────────┐
│  TIER 1: WORKING MEMORY (In-Request)                    │
│  Scope: Single LLM call                                 │
│  Store: Python dict / LangGraph state                   │
│  Content: Current prompt context, tool results          │
│  TTL: Duration of one agent invocation                  │
└──────────────────────────┬──────────────────────────────┘
                           │ Promoted on response
┌──────────────────────────▼──────────────────────────────┐
│  TIER 2: CONVERSATION MEMORY (Session-scoped)           │
│  Scope: One user session / chat thread                  │
│  Store: Redis (key: session_id)                         │
│  Content: Rolling window of last N messages             │
│  TTL: 24 hours (configurable)                           │
│  Strategy: Sliding window (last 10 turns) + summary     │
└──────────────────────────┬──────────────────────────────┘
                           │ Persisted on project save
┌──────────────────────────▼──────────────────────────────┐
│  TIER 3: PROJECT MEMORY (Long-term)                     │
│  Scope: A named startup project (can span sessions)     │
│  Store: IBM Cloudant (document per project)             │
│  Content: All agent outputs, blueprint versions,        │
│           founder preferences, iteration history        │
│  TTL: Permanent (user-deleted)                          │
└─────────────────────────────────────────────────────────┘
```

### 5.2 Memory Strategy Decisions

| Decision | Rationale |
|---|---|
| Sliding window for conversation | Prevents context overflow; LLMs have finite context windows; Granite-based models have specific token limits |
| Conversation summarization | When window fills, summarize older turns using Granite (smaller, cheaper call) rather than truncate — preserves key decisions |
| Project memory in Cloudant | Enables multi-session projects; users can return days later and continue refining; Cloudant is IBM Cloud Lite eligible |
| Separation of tiers | Avoids polluting project memory with transient chat noise; keeps long-term data clean and queryable |

### 5.3 Project Memory Schema (Cloudant Document)

```json
{
  "_id": "project_{uuid}",
  "user_id": "user_{uuid}",
  "project_name": "string",
  "idea_summary": "string",
  "industry": "string",
  "stage": "string",
  "geography": "string",
  "created_at": "ISO8601",
  "updated_at": "ISO8601",
  "blueprint_versions": [
    {
      "version": 1,
      "created_at": "ISO8601",
      "sections": {
        "market_intel": { ...AgentOutput },
        "business_model": { ...AgentOutput },
        "financial_model": { ...AgentOutput },
        "legal_risk": { ...AgentOutput },
        "pitch_narrative": { ...AgentOutput }
      }
    }
  ],
  "conversation_summary": "string",
  "user_preferences": { "tone": "string", "depth": "string" }
}
```

---

## 6. RAG Workflow

### 6.1 Knowledge Base Composition

The vector database is seeded with curated domain knowledge across these categories:

| Corpus | Content | Format |
|---|---|---|
| `startup_playbooks` | YC Startup School content, Lean Startup, Zero to One summaries | PDF/Markdown |
| `market_reports` | Industry reports (Gartner, McKinsey, Statista abstracts), sector overviews | PDF/Markdown |
| `financial_benchmarks` | SaaS metrics benchmarks, unit economics data by industry | CSV/Markdown |
| `legal_regulatory` | Entity types by country, GDPR/PDPA/SEBI overview, IP basics | Markdown |
| `pitch_examples` | Anonymized successful pitch deck structures, investor frameworks | Markdown |
| `competitor_profiles` | Startup ecosystem data (Crunchbase-style summaries, not live API) | JSON/Markdown |

### 6.2 Ingestion Pipeline

```
Raw Documents (PDF, MD, TXT, CSV)
        ↓
  Document Loader (LangChain loaders or custom)
        ↓
  Chunking Strategy:
    - Text: Recursive character splitter (512 tokens, 64 overlap)
    - Tables: Row-aware splitter
    - PDFs: Page-level with header detection
        ↓
  Metadata Enrichment:
    { source, corpus_type, industry_tags, date, chunk_index }
        ↓
  Embedding Generation (watsonx.ai embed endpoint, Granite embedding)
        ↓
  Upsert to Milvus (collection per corpus type)
        ↓
  Index Rebuild (IVF_FLAT index for Lite, HNSW for prod)
```

### 6.3 Retrieval Flow (Per RAG Tool Call)

```
Agent sends query string + metadata_filter
        ↓
  Embed query → 768-dim vector
        ↓
  Milvus ANN search (top-K=10, cosine similarity)
  + metadata filter (corpus_type, industry_tags)
        ↓
  MMR re-ranking → top-K=5 diverse chunks
        ↓
  Assemble context: [chunk_text + source_citation]
        ↓
  Inject into Granite prompt as <context> block
        ↓
  LLM generates grounded response
        ↓
  Citations array attached to response object
```

**Design Decision:** Metadata filters on `corpus_type` and `industry_tags` prevent cross-contamination (e.g., legal chunks appearing in financial projections). Each sub-agent passes its own filter to the RAG tool.

---

## 7. Database Schema

VentureForge AI uses three data stores, each purpose-fit for its data type.

### 7.1 IBM Cloudant (NoSQL — Operational Data)

**Collections (databases in Cloudant terminology):**

**`users`**
```
Document:
  _id: user_{uuid}
  email: string (indexed)
  name: string
  created_at: ISO8601
  plan: "lite" | "pro"
  project_ids: [string]
```

**`projects`**
```
Document:
  _id: project_{uuid}
  user_id: string (indexed)
  project_name: string
  idea_summary: string
  industry: string
  stage: "idea" | "mvp" | "growth" | "scale"
  geography: string
  created_at: ISO8601
  updated_at: ISO8601
  status: "draft" | "complete" | "archived"
  blueprint_versions: [BlueprintVersion]
  conversation_summary: string
  user_preferences: PreferencesObject
```

**`agent_runs`**
```
Document:
  _id: run_{uuid}
  project_id: string (indexed)
  session_id: string
  agent_name: string
  status: "pending" | "running" | "success" | "failed"
  started_at: ISO8601
  completed_at: ISO8601
  inputs: object
  outputs: object
  tool_calls: [ToolCallRecord]
  xai_metadata: XAIMetadataObject
  token_usage: { prompt_tokens: int, completion_tokens: int }
```

### 7.2 Milvus Vector Database (Semantic Search)

**Collections:**

**`knowledge_chunks`**
```
Fields:
  id: INT64 (primary key, auto-increment)
  chunk_id: VARCHAR(64) (UUID)
  text: VARCHAR(4096)
  embedding: FLOAT_VECTOR(768)
  source: VARCHAR(256)
  corpus_type: VARCHAR(64) [indexed]
  industry_tags: ARRAY<VARCHAR(32)> [indexed]
  document_title: VARCHAR(256)
  chunk_index: INT32
  created_at: INT64 (unix timestamp)

Index: HNSW on embedding field (M=16, efConstruction=200)
Metric: COSINE
```

### 7.3 Redis (Session & Cache Layer)

**Key patterns:**

```
session:{session_id}:messages       → List<Message> (TTL: 24h)
session:{session_id}:summary        → String (TTL: 24h)
project:{project_id}:cache          → Serialized blueprint JSON (TTL: 1h)
ratelimit:{user_id}:{endpoint}      → Counter (TTL: 60s)
lock:project:{project_id}           → Mutex lock (TTL: 30s)
```

**Design Decision:** Redis is used for session memory rather than Cloudant because: (a) it has sub-millisecond read/write latency needed for real-time conversation, (b) native TTL support eliminates manual cleanup jobs, (c) it supports atomic operations for rate limiting.

### 7.4 IBM Cloud Object Storage (COS)

**Bucket structure:**
```
ventureforge-knowledge-base/
  ├── raw/                    ← Uploaded source documents
  │   ├── startup_playbooks/
  │   ├── market_reports/
  │   └── legal_regulatory/
  └── processed/              ← Chunked/embedded versions (for re-indexing)

ventureforge-outputs/
  ├── blueprints/
  │   └── {user_id}/{project_id}/blueprint_v{n}.pdf
  └── pitch_decks/
      └── {user_id}/{project_id}/pitch_v{n}.md
```

---

## 8. Explainable AI (XAI) Architecture

### 8.1 Explainability Principles

VentureForge AI implements "Transparent AI" — every claim in the blueprint is traceable to its source.

**Three levels of explainability:**

1. **Source-Level** — Which documents/chunks from the knowledge base were used
2. **Reasoning-Level** — Which assumptions or frameworks the agent applied
3. **Decision-Level** — Why the orchestrator chose a specific agent path or tool

### 8.2 XAI Metadata Schema

Every agent output carries an `xai_metadata` block:

```json
{
  "xai_metadata": {
    "agent": "MarketIntelAgent",
    "model": "ibm/granite-13b-chat-v2",
    "reasoning_steps": [
      "Retrieved 5 market report chunks for SaaS industry India",
      "Applied TAM/SAM/SOM framework from startup_playbooks corpus",
      "Cross-referenced competitor profiles for validation"
    ],
    "sources": [
      {
        "chunk_id": "abc123",
        "document": "India SaaS Market Report 2024",
        "corpus_type": "market_reports",
        "relevance_score": 0.91,
        "excerpt": "India's SaaS market is projected to reach..."
      }
    ],
    "assumptions": [
      "Market growth rate assumed at 18% CAGR based on retrieved benchmarks"
    ],
    "confidence_level": "high | medium | low",
    "disclaimer": "Estimates are AI-generated and should be validated with primary research"
  }
}
```

### 8.3 XAI Display in Frontend

- Every blueprint section has a collapsible "Why did AI say this?" panel
- Source citations are hyperlinked to the source document (via COS presigned URLs)
- Confidence level is color-coded (green/amber/red)
- Full reasoning trace is exportable as JSON

---

## 9. Folder Structure

```
ventureforge-ai/
│
├── README.md
├── .env.example
├── .gitignore
├── docker-compose.yml              ← Local dev: Milvus, Redis
├── pyproject.toml                  ← Python project config (Poetry)
│
├── backend/
│   ├── main.py                     ← FastAPI app entry point
│   ├── config.py                   ← Settings (pydantic-settings, env vars)
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   ├── routes/
│   │   │   ├── projects.py         ← CRUD for projects
│   │   │   ├── blueprints.py       ← Blueprint generation endpoints
│   │   │   ├── chat.py             ← Conversational refinement endpoints
│   │   │   └── health.py           ← Health check
│   │   ├── middleware/
│   │   │   ├── auth.py             ← JWT / IBM App ID validation
│   │   │   └── rate_limit.py       ← Redis-based rate limiting
│   │   └── schemas/
│   │       ├── project.py          ← Pydantic request/response models
│   │       ├── blueprint.py
│   │       └── chat.py
│   │
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── orchestrator.py         ← OrchestratorAgent (LangGraph graph)
│   │   ├── market_intel.py         ← MarketIntelAgent
│   │   ├── business_model.py       ← BusinessModelAgent
│   │   ├── financial_model.py      ← FinancialModelAgent
│   │   ├── legal_risk.py           ← LegalRiskAgent
│   │   ├── pitch_writer.py         ← PitchWriterAgent
│   │   └── base_agent.py           ← Abstract base class for all agents
│   │
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── rag_tool.py             ← RAG retrieval tool
│   │   ├── web_search_tool.py      ← Web search tool
│   │   ├── calculator_tool.py      ← Financial formula tool
│   │   ├── chart_tool.py           ← Chart data generator
│   │   ├── memory_tool.py          ← Read/write memory tool
│   │   ├── document_formatter.py   ← Blueprint formatter tool
│   │   └── explainability_tool.py  ← XAI tagging tool
│   │
│   ├── memory/
│   │   ├── __init__.py
│   │   ├── conversation_memory.py  ← Redis-backed sliding window
│   │   ├── project_memory.py       ← Cloudant-backed project state
│   │   └── summarizer.py           ← Granite-based conversation summarizer
│   │
│   ├── rag/
│   │   ├── __init__.py
│   │   ├── ingestion.py            ← Document loader + chunker
│   │   ├── embedder.py             ← watsonx.ai embedding wrapper
│   │   ├── retriever.py            ← Milvus search + MMR re-ranking
│   │   └── pipeline.py             ← End-to-end RAG pipeline
│   │
│   ├── llm/
│   │   ├── __init__.py
│   │   ├── watsonx_client.py       ← IBM watsonx.ai API client wrapper
│   │   └── prompts/
│   │       ├── orchestrator.py
│   │       ├── market_intel.py
│   │       ├── business_model.py
│   │       ├── financial_model.py
│   │       ├── legal_risk.py
│   │       └── pitch_writer.py
│   │
│   ├── db/
│   │   ├── __init__.py
│   │   ├── cloudant_client.py      ← IBM Cloudant client
│   │   ├── milvus_client.py        ← Milvus vector DB client
│   │   ├── redis_client.py         ← Redis client
│   │   └── cos_client.py           ← IBM COS client
│   │
│   └── utils/
│       ├── __init__.py
│       ├── logger.py               ← Structured logging
│       ├── telemetry.py            ← OpenTelemetry tracing
│       └── validators.py           ← Input validation utilities
│
├── frontend/
│   ├── package.json
│   ├── src/
│   │   ├── App.tsx
│   │   ├── pages/
│   │   │   ├── Home.tsx
│   │   │   ├── ProjectDashboard.tsx
│   │   │   └── BlueprintViewer.tsx
│   │   ├── components/
│   │   │   ├── BlueprintSection.tsx
│   │   │   ├── XAIPanel.tsx        ← Collapsible explainability panel
│   │   │   ├── ChatInterface.tsx
│   │   │   └── ProgressTracker.tsx ← Real-time agent progress
│   │   └── services/
│   │       └── api.ts              ← API client
│   └── public/
│
├── ingestion/
│   ├── seed_knowledge_base.py      ← One-time script to ingest corpus
│   └── knowledge_base/
│       ├── startup_playbooks/
│       ├── market_reports/
│       ├── financial_benchmarks/
│       ├── legal_regulatory/
│       ├── pitch_examples/
│       └── competitor_profiles/
│
├── tests/
│   ├── unit/
│   │   ├── test_agents.py
│   │   ├── test_tools.py
│   │   └── test_rag.py
│   ├── integration/
│   │   └── test_orchestrator.py
│   └── fixtures/
│
└── deployment/
    ├── Dockerfile.backend
    ├── Dockerfile.frontend
    ├── ibm-cloud/
    │   ├── code-engine-backend.yaml   ← IBM Code Engine deployment
    │   └── code-engine-frontend.yaml
    └── k8s/                           ← Optional Kubernetes manifests
```

---

## 10. API Design

### 10.1 API Conventions

- **Protocol:** REST over HTTPS
- **Format:** JSON request/response bodies
- **Auth:** Bearer JWT token (IBM App ID)
- **Streaming:** Server-Sent Events (SSE) for blueprint generation progress
- **Versioning:** URL-based (`/api/v1/`)
- **Error format:** `{ "error": "code", "message": "human-readable", "trace_id": "uuid" }`

### 10.2 Core Endpoints

#### Authentication
```
POST   /api/v1/auth/login           ← IBM App ID token exchange
POST   /api/v1/auth/refresh         ← Token refresh
```

#### Projects
```
GET    /api/v1/projects             ← List user's projects
POST   /api/v1/projects             ← Create new project
GET    /api/v1/projects/{id}        ← Get project details + latest blueprint
PUT    /api/v1/projects/{id}        ← Update project metadata
DELETE /api/v1/projects/{id}        ← Archive project
```

#### Blueprint Generation (Core)
```
POST   /api/v1/projects/{id}/generate
  Body: { "sections": ["market_intel", "business_model", ...], "preferences": {...} }
  Response: SSE stream of AgentProgressEvent + final BlueprintDocument
```

#### Blueprint Sections
```
GET    /api/v1/projects/{id}/blueprints/latest       ← Get latest blueprint
GET    /api/v1/projects/{id}/blueprints/{version}    ← Get specific version
GET    /api/v1/projects/{id}/blueprints/export       ← Download as PDF (COS presigned URL)
```

#### Conversational Refinement
```
POST   /api/v1/projects/{id}/chat
  Body: { "session_id": "uuid", "message": "Can you make the financial model more conservative?" }
  Response: SSE stream of refined section output
```

#### XAI
```
GET    /api/v1/projects/{id}/blueprints/{version}/explain/{section}
  Response: XAIMetadata for that section (sources, reasoning, assumptions)
```

#### Admin / Health
```
GET    /api/v1/health               ← Service health + dependency status
GET    /api/v1/health/detailed      ← Detailed checks (DB, vector DB, LLM)
```

### 10.3 SSE Event Schema (Blueprint Generation)

```json
{ "event": "agent_started",   "data": { "agent": "MarketIntelAgent", "step": 1, "total_steps": 5 } }
{ "event": "agent_progress",  "data": { "agent": "MarketIntelAgent", "message": "Retrieving market data..." } }
{ "event": "agent_complete",  "data": { "agent": "MarketIntelAgent", "section": "market_intel", "preview": "..." } }
{ "event": "blueprint_ready", "data": { "blueprint_id": "uuid", "version": 1, "download_url": "..." } }
{ "event": "error",           "data": { "agent": "string", "message": "string", "recoverable": true } }
```

---

## 11. Deployment Architecture

### 11.1 IBM Cloud Lite Deployment

```
┌─────────────────────────────────────────────────────────────────┐
│                      IBM CLOUD (LITE TIER)                      │
│                                                                 │
│  ┌──────────────────┐    ┌──────────────────────────────────┐  │
│  │  IBM Code Engine  │    │         IBM watsonx.ai           │  │
│  │  (Backend API)    │    │  Granite LLM inference endpoint  │  │
│  │  FastAPI container│    │  Embedding model endpoint        │  │
│  └────────┬─────────┘    └──────────────────────────────────┘  │
│           │                                                      │
│  ┌────────▼─────────┐    ┌──────────────────────────────────┐  │
│  │  IBM Code Engine  │    │       IBM Cloudant (Lite)         │  │
│  │  (Frontend SPA)   │    │  users, projects, agent_runs     │  │
│  │  React static     │    └──────────────────────────────────┘  │
│  └──────────────────┘                                           │
│                           ┌──────────────────────────────────┐  │
│  ┌───────────────────┐    │      IBM Cloud Object Storage     │  │
│  │  IBM App ID        │    │  knowledge base + outputs        │  │
│  │  (Authentication) │    └──────────────────────────────────┘  │
│  └───────────────────┘                                           │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│            EXTERNAL / SELF-HOSTED (Docker Compose)              │
│                                                                 │
│  Milvus Lite (embedded, no separate service for prototype)      │
│  Redis (IBM Cloud Databases for Redis — Lite tier OR local)     │
└─────────────────────────────────────────────────────────────────┘
```

### 11.2 Environment Strategy

| Environment | Milvus | Redis | LLM |
|---|---|---|---|
| **Local Dev** | Milvus Lite (embedded) | Redis Docker | watsonx.ai API (dev key) |
| **IBM Cloud Prototype** | Milvus Lite bundled in container | IBM Cloud Databases Redis (Lite) | watsonx.ai (project key) |
| **Production Scale** | Milvus Standalone or Zilliz Cloud | IBM Cloud Databases Redis | watsonx.ai (production key) |

### 11.3 IBM Code Engine Rationale

IBM Code Engine is chosen over IBM Kubernetes Service for the prototype because:
- Serverless container deployment — no cluster management overhead
- Available on IBM Cloud Lite tier (free allowance)
- Auto-scales to zero when idle (cost-efficient for a student project)
- Supports environment variable injection from IBM Secrets Manager

### 11.4 Security Design

| Concern | Solution |
|---|---|
| API Authentication | IBM App ID — OIDC/OAuth2 JWT tokens |
| Secrets management | IBM Secrets Manager or Code Engine env vars (not in code) |
| LLM API key | Injected as environment variable; never in source code |
| Data encryption at rest | IBM COS and Cloudant encrypt by default |
| CORS | Configured to allow only the frontend domain |
| Rate limiting | Redis-based per-user rate limiting on all generation endpoints |

---

## 12. Sub-Tasks for Implementation

---

### Sub-Task 1: Project Scaffolding & Configuration
- **Intent:** Establish the project structure, dependency management, and environment configuration
- **Expected Outcomes:** `pyproject.toml`, `docker-compose.yml`, `.env.example`, base `config.py`, folder skeleton all present and consistent
- **Todo List:**
  - [ ] Initialize Poetry project with Python 3.11+
  - [ ] Add core dependencies: fastapi, uvicorn, langchain, langgraph, ibm-watsonx-ai, pymilvus, redis, cloudant, pydantic-settings
  - [ ] Create `.env.example` with all required IBM Cloud environment variables
  - [ ] Create `docker-compose.yml` for Milvus Lite + Redis local dev
  - [ ] Create `config.py` using pydantic-settings to load all env vars
  - [ ] Create the full folder skeleton (empty `__init__.py` files)
- **Relevant Context:** See folder structure in Section 9
- **Status:** [ ] pending

---

### Sub-Task 2: IBM watsonx.ai LLM Client
- **Intent:** Create a reusable wrapper for IBM watsonx.ai inference and embedding APIs
- **Expected Outcomes:** `watsonx_client.py` wrapping text generation and embedding endpoints; configurable model ID; error handling for API limits
- **Todo List:**
  - [ ] Implement `WatsonxClient` class using `ibm-watsonx-ai` SDK
  - [ ] Support `generate(prompt, params)` for Granite LLM calls
  - [ ] Support `embed(texts)` for vector embedding generation
  - [ ] Add retry logic with exponential backoff for rate limit errors
  - [ ] Unit test with a sample prompt
- **Relevant Context:** `backend/llm/watsonx_client.py`, IBM watsonx.ai Python SDK docs
- **Status:** [ ] pending

---

### Sub-Task 3: Database Clients
- **Intent:** Initialize and test all three data store clients (Cloudant, Milvus, Redis, COS)
- **Expected Outcomes:** Working client modules for each store; connection tested in `health.py` endpoint
- **Todo List:**
  - [ ] Implement `cloudant_client.py` (IBM Cloudant Python SDK)
  - [ ] Implement `milvus_client.py` (pymilvus; create `knowledge_chunks` collection with schema from Section 7.2)
  - [ ] Implement `redis_client.py` (redis-py async client)
  - [ ] Implement `cos_client.py` (ibm-cos-sdk; upload/download/presigned URL methods)
  - [ ] Wire all clients to `health.py` endpoint
- **Relevant Context:** `backend/db/`, Section 7 (Database Schema)
- **Status:** [ ] pending

---

### Sub-Task 4: RAG Pipeline
- **Intent:** Build the full RAG pipeline — ingestion, embedding, retrieval, and context assembly
- **Expected Outcomes:** `seed_knowledge_base.py` ingests sample documents; `rag_tool.py` returns grounded context for any query
- **Todo List:**
  - [ ] Implement `ingestion.py` with recursive character chunking
  - [ ] Implement `embedder.py` wrapping watsonx.ai embed endpoint
  - [ ] Implement `retriever.py` with Milvus ANN search + MMR re-ranking
  - [ ] Implement `pipeline.py` orchestrating ingestion → embed → upsert
  - [ ] Create sample knowledge base files in `ingestion/knowledge_base/`
  - [ ] Run `seed_knowledge_base.py` and verify chunks in Milvus
  - [ ] Implement `rag_tool.py` using retriever + Granite generation
- **Relevant Context:** `backend/rag/`, `ingestion/`, Section 6 (RAG Workflow)
- **Status:** [ ] pending

---

### Sub-Task 5: Memory Architecture
- **Intent:** Implement the three-tier memory model
- **Expected Outcomes:** Conversation memory persists/retrieves from Redis; project memory persists/retrieves from Cloudant; summarizer compresses old conversations
- **Todo List:**
  - [ ] Implement `conversation_memory.py` with sliding window + Redis
  - [ ] Implement `project_memory.py` with Cloudant CRUD
  - [ ] Implement `summarizer.py` using Granite (small model call)
  - [ ] Implement `memory_tool.py` wrapping both memory types as a LangGraph tool
- **Relevant Context:** `backend/memory/`, Section 5 (Memory Architecture)
- **Status:** [ ] pending

---

### Sub-Task 6: Sub-Agents Implementation
- **Intent:** Implement all five sub-agents with their system prompts, tool bindings, and output schemas
- **Expected Outcomes:** Each agent can be invoked independently and returns a structured output with XAI metadata
- **Todo List:**
  - [ ] Create `base_agent.py` abstract class
  - [ ] Write system prompts for all 5 agents in `backend/llm/prompts/`
  - [ ] Implement `market_intel.py` agent
  - [ ] Implement `business_model.py` agent
  - [ ] Implement `financial_model.py` agent
  - [ ] Implement `legal_risk.py` agent
  - [ ] Implement `pitch_writer.py` agent
  - [ ] Unit test each agent with a sample startup idea
- **Relevant Context:** `backend/agents/`, Section 3 (Sub-Agent Responsibilities), Section 8 (XAI)
- **Status:** [ ] pending

---

### Sub-Task 7: Agent Orchestrator (LangGraph)
- **Intent:** Build the OrchestratorAgent as a LangGraph state graph that dispatches sub-agents in the correct order
- **Expected Outcomes:** End-to-end blueprint generation from a single idea input; dependency ordering enforced; SSE progress events emitted
- **Todo List:**
  - [ ] Define LangGraph state schema (typed dict with all agent outputs)
  - [ ] Implement intent parsing node
  - [ ] Implement task graph construction (dynamic, based on requested sections)
  - [ ] Wire all 5 sub-agents as graph nodes
  - [ ] Implement aggregation and formatting node
  - [ ] Implement XAI metadata assembly node
  - [ ] Add SSE event emission at each node transition
  - [ ] Integration test with a full startup idea
- **Relevant Context:** `backend/agents/orchestrator.py`, Section 2 (Orchestrator Design)
- **Status:** [ ] pending

---

### Sub-Task 8: FastAPI Application & API Routes
- **Intent:** Build the REST API layer with all endpoints, auth middleware, and SSE streaming
- **Expected Outcomes:** All endpoints from Section 10.2 are functional; auth middleware validates IBM App ID JWTs; rate limiting active
- **Todo List:**
  - [ ] Set up `main.py` with FastAPI app, CORS, lifespan events
  - [ ] Implement `auth.py` middleware (IBM App ID JWT validation)
  - [ ] Implement `rate_limit.py` middleware (Redis-based)
  - [ ] Implement all route files: projects, blueprints, chat, health
  - [ ] Wire orchestrator to `/generate` endpoint with SSE streaming
  - [ ] Implement XAI explain endpoint
  - [ ] Test all endpoints with Postman/httpx
- **Relevant Context:** `backend/api/`, Section 10 (API Design)
- **Status:** [ ] pending

---

### Sub-Task 9: Frontend (React)
- **Intent:** Build the React SPA for project management, blueprint viewing, chat refinement, and XAI display
- **Expected Outcomes:** Users can create a project, trigger generation, see real-time progress, read blueprints with collapsible XAI panels, and refine via chat
- **Todo List:**
  - [ ] Scaffold React app (Vite + TypeScript + TailwindCSS)
  - [ ] Implement IBM Carbon Design System or custom IBM-themed components
  - [ ] Build `Home.tsx` (landing + idea input)
  - [ ] Build `ProjectDashboard.tsx` (project list + status)
  - [ ] Build `BlueprintViewer.tsx` (section-by-section display)
  - [ ] Build `XAIPanel.tsx` (collapsible sources + reasoning)
  - [ ] Build `ChatInterface.tsx` (refinement conversation)
  - [ ] Build `ProgressTracker.tsx` (SSE-driven real-time agent progress)
  - [ ] Connect to backend via `api.ts` service layer
- **Relevant Context:** `frontend/src/`, Section 8.3 (XAI Display)
- **Status:** [ ] pending

---

### Sub-Task 10: Deployment to IBM Cloud
- **Intent:** Containerize and deploy to IBM Code Engine; configure all IBM Cloud service bindings
- **Expected Outcomes:** Backend and frontend running on IBM Code Engine; all IBM Cloud services connected; `/health` endpoint returns all green
- **Todo List:**
  - [ ] Write `Dockerfile.backend` (multi-stage, non-root user)
  - [ ] Write `Dockerfile.frontend` (nginx static serving)
  - [ ] Push images to IBM Container Registry
  - [ ] Create Code Engine project and deploy both applications
  - [ ] Configure environment variables via Code Engine secrets
  - [ ] Bind IBM App ID, Cloudant, COS service credentials
  - [ ] Run `seed_knowledge_base.py` against production Milvus
  - [ ] Validate full end-to-end flow in production
- **Relevant Context:** `deployment/`, Section 11 (Deployment Architecture)
- **Status:** [ ] pending

---

## Appendix: IBM Granite Model Selection

| Use Case | Recommended Model |
|---|---|
| Blueprint generation (main) | `ibm/granite-13b-chat-v2` |
| Conversation summarization | `ibm/granite-3b-code-instruct` or `ibm/granite-13b-chat-v2` (lighter call) |
| Embeddings | `ibm/slate-125m-english-rtrvr` (available on watsonx.ai) |

**Design Decision:** `granite-13b-chat-v2` is chosen as the primary model because it is optimized for instruction-following and business reasoning tasks, which map well to startup blueprint generation. For embedding, `slate-125m-english-rtrvr` is IBM's retrieval-optimized embedding model available on watsonx.ai.

---

## Appendix: Key IBM Cloud Lite Tier Services Used

| Service | Lite Tier Limits | Usage in VentureForge AI |
|---|---|---|
| IBM watsonx.ai | 50K tokens/month (free) | LLM inference + embeddings |
| IBM Cloudant | 1 GB storage, 20 reads/sec | User, project, agent run documents |
| IBM Cloud Object Storage | 25 GB free | Knowledge base + blueprint exports |
| IBM App ID | 1,000 events/month | User authentication |
| IBM Code Engine | 400 vCPU-s/month free | Backend + frontend container hosting |

---

*Plan authored for IBM SkillsBuild AICTE 2026 — Problem Statement 20*
*VentureForge AI — Enterprise Startup Blueprint Generator Agent*
