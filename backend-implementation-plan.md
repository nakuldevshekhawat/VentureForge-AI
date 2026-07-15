# VentureForge AI — Backend Implementation Plan
## Complete FastAPI Backend (Sub-Tasks 1–8)

**Parent Plan:** `ventureforge-ai-architecture-plan.md`
**Scope:** Full Python backend — scaffolding, LLM client, DB clients, RAG pipeline, memory, agents, orchestrator, API routes, middleware
**Out of scope:** React frontend (Sub-Task 9), IBM Cloud deployment (Sub-Task 10)

---

## Execution Order & Dependencies

```
ST-1 (Scaffold)
  └─> ST-2 (LLM Client)
  └─> ST-3 (DB Clients)
        └─> ST-4 (RAG Pipeline)    [needs ST-2 + ST-3]
        └─> ST-5 (Memory)          [needs ST-3]
              └─> ST-6 (Agents)    [needs ST-2 + ST-4 + ST-5]
                    └─> ST-7 (Orchestrator) [needs ST-6]
                          └─> ST-8 (API Layer) [needs ST-7]
```

---

## Sub-Task 1 — Project Scaffolding & Configuration
- **Status:** [ ] pending

### Intent
Establish the project root, dependency manifest, environment variable contract, local dev infrastructure (Docker Compose), and the full folder skeleton. Every subsequent sub-task depends on this foundation being correct.

### Expected Outcomes
- `pyproject.toml` lists all dependencies with pinned ranges
- `.env.example` documents every required environment variable
- `docker-compose.yml` starts Milvus Lite standalone + Redis with one command
- `backend/config.py` loads all settings via pydantic-settings with type validation
- All `__init__.py` stubs exist so Python treats every folder as a package
- `.gitignore` excludes secrets, `__pycache__`, `.env`, vector DB data

### Files to Create
```
pyproject.toml
.env.example
.gitignore
docker-compose.yml
backend/__init__.py
backend/main.py                         (stub — full implementation in ST-8)
backend/config.py
backend/api/__init__.py
backend/api/routes/__init__.py
backend/api/middleware/__init__.py
backend/api/schemas/__init__.py
backend/agents/__init__.py
backend/tools/__init__.py
backend/memory/__init__.py
backend/rag/__init__.py
backend/llm/__init__.py
backend/llm/prompts/__init__.py
backend/db/__init__.py
backend/utils/__init__.py
```

### Key Design Decisions
- **Poetry** chosen over pip+requirements.txt for deterministic dependency locking
- **pydantic-settings** for config: type-checked, validates on startup, fails fast if env var missing
- **Milvus standalone** in Docker (not Milvus Lite embedded) chosen for local dev to match production topology
- All IBM Cloud credentials are env vars only; never hardcoded

### pyproject.toml Dependencies
```
python = "^3.11"
fastapi = "^0.111"
uvicorn = {extras = ["standard"], version = "^0.29"}
pydantic = "^2.7"
pydantic-settings = "^2.3"
langchain = "^0.2"
langchain-community = "^0.2"
langgraph = "^0.1"
ibm-watsonx-ai = "^1.0"
pymilvus = "^2.4"
redis = {extras = ["hiredis"], version = "^5.0"}
cloudant = "^2.15"           (ibmcloudant SDK)
ibm-cos-sdk = "^2.13"
httpx = "^0.27"              (async HTTP for tool calls)
python-jose = {extras = ["cryptography"], version = "^3.3"}   (JWT)
tenacity = "^8.3"            (retry logic)
structlog = "^24.1"          (structured logging)
opentelemetry-sdk = "^1.24"
opentelemetry-instrumentation-fastapi = "^0.45b0"
python-multipart = "^0.0.9"
markdown = "^3.6"

[dev]
pytest = "^8.2"
pytest-asyncio = "^0.23"
httpx = "^0.27"
```

### .env.example Variables
```
# IBM watsonx.ai
WATSONX_API_KEY=
WATSONX_PROJECT_ID=
WATSONX_URL=https://us-south.ml.cloud.ibm.com
WATSONX_LLM_MODEL_ID=ibm/granite-13b-chat-v2
WATSONX_EMBED_MODEL_ID=ibm/slate-125m-english-rtrvr

# IBM Cloudant
CLOUDANT_URL=
CLOUDANT_APIKEY=
CLOUDANT_DB_USERS=vf_users
CLOUDANT_DB_PROJECTS=vf_projects
CLOUDANT_DB_AGENT_RUNS=vf_agent_runs

# IBM Cloud Object Storage
COS_API_KEY=
COS_INSTANCE_CRN=
COS_ENDPOINT=https://s3.us-south.cloud-object-storage.appdomain.cloud
COS_KB_BUCKET=ventureforge-knowledge-base
COS_OUTPUTS_BUCKET=ventureforge-outputs

# IBM App ID
APPID_ISSUER=
APPID_JWKS_URI=
APPID_CLIENT_ID=

# Milvus
MILVUS_HOST=localhost
MILVUS_PORT=19530
MILVUS_COLLECTION=knowledge_chunks

# Redis
REDIS_URL=redis://localhost:6379/0

# Application
APP_ENV=development
APP_SECRET_KEY=changeme-local-dev-only
FRONTEND_URL=http://localhost:5173
RATE_LIMIT_PER_MINUTE=10
CONVERSATION_WINDOW_SIZE=10
CONVERSATION_TTL_HOURS=24
```

### Todo List
- [ ] Create `pyproject.toml` with all dependencies
- [ ] Create `.env.example` with all required env variables (see above)
- [ ] Create `.gitignore`
- [ ] Create `docker-compose.yml` (Milvus etcd + minio + standalone + Redis)
- [ ] Create `backend/config.py` with `Settings` class (pydantic BaseSettings)
- [ ] Create all `__init__.py` stubs for every package directory
- [ ] Create `backend/main.py` stub (FastAPI app, lifespan, include_router placeholder)

---

## Sub-Task 2 — IBM watsonx.ai LLM Client
- **Status:** [ ] pending

### Intent
Provide a single, reusable async wrapper around the IBM watsonx.ai Python SDK. All agents and RAG pipeline use this client exclusively — no direct SDK calls outside this module.

### Expected Outcomes
- `WatsonxClient` class with `generate()` and `embed()` methods
- Exponential backoff retry on rate-limit (429) and transient (5xx) errors
- Token usage tracked and returned on every call for observability
- Configurable generation parameters (max_tokens, temperature, top_p, stop sequences)
- Synchronous SDK wrapped in `asyncio.run_in_executor` to not block the event loop

### Files to Create
```
backend/llm/watsonx_client.py
```

### WatsonxClient Interface
```python
class WatsonxClient:
    async def generate(
        self,
        prompt: str,
        model_id: str | None = None,   # falls back to config default
        max_tokens: int = 2048,
        temperature: float = 0.7,
        stop_sequences: list[str] | None = None
    ) -> GenerateResult:
        # returns: text, model_id, token_usage

    async def embed(
        self,
        texts: list[str],
        model_id: str | None = None    # falls back to embed default
    ) -> list[list[float]]:
        # returns: list of 768-dim float vectors
```

### Todo List
- [ ] Create `backend/llm/watsonx_client.py`
- [ ] Implement `WatsonxClient.__init__` using `ibm_watsonx_ai.foundation_models.ModelInference`
- [ ] Implement `generate()` wrapping `model.generate_text()` with retry via `tenacity`
- [ ] Implement `embed()` wrapping `ibm_watsonx_ai.foundation_models.embeddings.Embeddings`
- [ ] Define `GenerateResult` dataclass: `text`, `model_id`, `prompt_tokens`, `completion_tokens`
- [ ] Add module-level `get_watsonx_client()` singleton factory

---

## Sub-Task 3 — Database Clients
- **Status:** [ ] pending

### Intent
Initialize typed, singleton clients for all four data stores. Each client encapsulates the connection, provides domain-specific methods, and is injected via FastAPI dependency injection.

### Expected Outcomes
- `CloudantClient` with document CRUD for users, projects, agent_runs databases
- `MilvusClient` with collection management, upsert, and ANN search
- `RedisClient` with typed key-value operations matching the key patterns from the architecture plan
- `COSClient` with upload, download, and presigned URL generation
- All four clients return `healthy: bool` for the health check endpoint

### Files to Create
```
backend/db/cloudant_client.py
backend/db/milvus_client.py
backend/db/redis_client.py
backend/db/cos_client.py
```

### CloudantClient Methods
```python
# users
async def get_user(user_id: str) -> dict | None
async def create_user(user_data: dict) -> str          # returns _id
async def update_user(user_id: str, updates: dict) -> None
async def find_user_by_email(email: str) -> dict | None

# projects
async def get_project(project_id: str) -> dict | None
async def list_projects_for_user(user_id: str) -> list[dict]
async def create_project(project_data: dict) -> str
async def update_project(project_id: str, updates: dict) -> None
async def delete_project(project_id: str) -> None

# agent_runs
async def create_agent_run(run_data: dict) -> str
async def update_agent_run(run_id: str, updates: dict) -> None
async def get_runs_for_project(project_id: str) -> list[dict]
```

### MilvusClient Methods
```python
def ensure_collection() -> None              # idempotent schema creation
def upsert_chunks(chunks: list[ChunkRecord]) -> None
def search(
    query_vector: list[float],
    corpus_filter: str | None,
    top_k: int = 10
) -> list[SearchResult]
def delete_chunks(chunk_ids: list[str]) -> None
def health_check() -> bool
```

### RedisClient Key Operations
```python
# conversation
async def push_message(session_id: str, message: dict) -> None
async def get_messages(session_id: str, window: int = 10) -> list[dict]
async def set_summary(session_id: str, summary: str) -> None
async def get_summary(session_id: str) -> str | None
async def expire_session(session_id: str, ttl_hours: int = 24) -> None

# cache
async def cache_blueprint(project_id: str, data: dict, ttl: int = 3600) -> None
async def get_cached_blueprint(project_id: str) -> dict | None
async def invalidate_blueprint_cache(project_id: str) -> None

# rate limiting
async def check_rate_limit(user_id: str, endpoint: str, limit: int, window: int) -> bool
```

### COSClient Methods
```python
async def upload_file(bucket: str, key: str, data: bytes, content_type: str) -> str
async def download_file(bucket: str, key: str) -> bytes
async def get_presigned_url(bucket: str, key: str, expiry: int = 3600) -> str
async def list_objects(bucket: str, prefix: str) -> list[str]
def health_check() -> bool
```

### Todo List
- [ ] Create `backend/db/cloudant_client.py` using `ibmcloudant` SDK; wrap sync calls in executor
- [ ] Create `backend/db/milvus_client.py` using `pymilvus`; define collection schema matching Section 7.2 of architecture plan
- [ ] Create `backend/db/redis_client.py` using `redis.asyncio`; implement all key-pattern operations
- [ ] Create `backend/db/cos_client.py` using `ibm_boto3`; implement upload/download/presigned URL
- [ ] Add `get_*_client()` singleton factories for each client
- [ ] Add `health_check()` to each client

---

## Sub-Task 4 — RAG Pipeline
- **Status:** [ ] pending

### Intent
Build the complete Retrieval-Augmented Generation pipeline: document ingestion into Milvus, query-time embedding + retrieval with MMR re-ranking, and the `rag_retrieve` tool that agents call. Also create the one-time knowledge base seeding script.

### Expected Outcomes
- Documents from `ingestion/knowledge_base/` can be chunked, embedded, and upserted into Milvus
- Given a natural-language query + corpus filter, the retriever returns top-5 diverse, relevant chunks with citations
- `rag_tool.py` wraps the retriever and returns a formatted context string + citations list
- Sample knowledge base markdown files exist in each corpus subfolder

### Files to Create
```
backend/rag/ingestion.py
backend/rag/embedder.py
backend/rag/retriever.py
backend/rag/pipeline.py
backend/tools/rag_tool.py
ingestion/seed_knowledge_base.py
ingestion/knowledge_base/startup_playbooks/intro.md
ingestion/knowledge_base/market_reports/saas_overview.md
ingestion/knowledge_base/financial_benchmarks/unit_economics.md
ingestion/knowledge_base/legal_regulatory/entity_types.md
ingestion/knowledge_base/pitch_examples/pitch_structure.md
ingestion/knowledge_base/competitor_profiles/profiles.md
```

### Ingestion Module Design
```python
# backend/rag/ingestion.py
class DocumentIngester:
    def load_documents(self, path: str) -> list[Document]
    def chunk_documents(
        self,
        documents: list[Document],
        chunk_size: int = 512,
        overlap: int = 64
    ) -> list[Chunk]
    # Chunk carries: text, source, corpus_type, industry_tags, document_title, chunk_index
```

### Embedder Design
```python
# backend/rag/embedder.py
class Embedder:
    async def embed_chunks(self, chunks: list[Chunk]) -> list[ChunkWithEmbedding]
    async def embed_query(self, query: str) -> list[float]
    # Batches calls to watsonx.ai; max 25 texts per batch
```

### Retriever Design — MMR Implementation
```python
# backend/rag/retriever.py
class Retriever:
    async def retrieve(
        self,
        query: str,
        corpus_filter: str | None = None,
        top_k_candidates: int = 10,
        top_k_final: int = 5,
        mmr_lambda: float = 0.6     # 0=max diversity, 1=max relevance
    ) -> list[RetrievedChunk]
    # Step 1: embed query
    # Step 2: Milvus ANN search for top_k_candidates
    # Step 3: MMR re-ranking to top_k_final
    # MMR score = lambda * relevance - (1-lambda) * max_similarity_to_selected
```

### RAG Tool Design
```python
# backend/tools/rag_tool.py
async def rag_retrieve(
    query: str,
    corpus_type: str | None = None,    # "market_reports", "startup_playbooks", etc.
    top_k: int = 5
) -> RagResult:
    # RagResult: context_text (assembled), citations (list[Citation])
    # Citation: chunk_id, document, corpus_type, relevance_score, excerpt
```

### Todo List
- [ ] Create `backend/rag/ingestion.py` with `DocumentIngester`; support `.md`, `.txt`, `.pdf` loading
- [ ] Create `backend/rag/embedder.py` with batched `embed_chunks()` and `embed_query()`
- [ ] Create `backend/rag/retriever.py` with MMR re-ranking logic
- [ ] Create `backend/rag/pipeline.py` composing ingester → embedder → milvus upsert
- [ ] Create `ingestion/seed_knowledge_base.py` CLI script (argparse, processes all corpus folders)
- [ ] Create one representative markdown file in each of the 6 corpus folders
- [ ] Create `backend/tools/rag_tool.py` wrapping retriever into tool interface

---

## Sub-Task 5 — Memory Architecture
- **Status:** [ ] pending

### Intent
Implement the three-tier memory system. Tier 1 (working memory) is just Python state. Tiers 2 and 3 need concrete implementations. The `memory_tool.py` provides a unified interface for agents to read/write both tiers 2 and 3.

### Expected Outcomes
- `ConversationMemory` maintains a rolling 10-turn window in Redis with automatic summarization when window is full
- `ProjectMemory` persists and retrieves project state to/from Cloudant with versioned blueprint storage
- `Summarizer` uses Granite to compress conversation history into a summary string
- `memory_tool.py` wraps both as a single tool that agents call by name

### Files to Create
```
backend/memory/conversation_memory.py
backend/memory/project_memory.py
backend/memory/summarizer.py
backend/tools/memory_tool.py
```

### ConversationMemory Design
```python
class ConversationMemory:
    async def add_message(self, session_id: str, role: str, content: str) -> None
        # Pushes to Redis list; if len > WINDOW_SIZE, triggers summarization
    async def get_context(self, session_id: str) -> ConversationContext
        # Returns: summary (str | None) + recent_messages (list[Message])
    async def clear(self, session_id: str) -> None
```

### ProjectMemory Design
```python
class ProjectMemory:
    async def save_blueprint_version(self, project_id: str, sections: dict) -> int
        # Appends to blueprint_versions array; returns version number
    async def get_latest_blueprint(self, project_id: str) -> BlueprintVersion | None
    async def get_blueprint_version(self, project_id: str, version: int) -> BlueprintVersion | None
    async def update_project_metadata(self, project_id: str, updates: dict) -> None
    async def get_full_context(self, project_id: str) -> dict
        # Returns project doc with all versions for use as agent context
```

### Summarizer Design
```python
class ConversationSummarizer:
    async def summarize(
        self,
        existing_summary: str | None,
        new_messages: list[Message]
    ) -> str
    # Uses Granite with a short, focused prompt:
    # "Summarize this conversation history for a startup blueprint assistant..."
```

### Memory Tool Design
```python
# backend/tools/memory_tool.py
async def memory_read(
    session_id: str,
    project_id: str,
    memory_type: Literal["conversation", "project", "both"]
) -> MemoryReadResult

async def memory_write(
    session_id: str,
    project_id: str,
    content: dict,
    memory_type: Literal["conversation", "project"]
) -> None
```

### Todo List
- [ ] Create `backend/memory/conversation_memory.py` with sliding window + auto-summarize trigger
- [ ] Create `backend/memory/summarizer.py` using `WatsonxClient.generate()`
- [ ] Create `backend/memory/project_memory.py` using `CloudantClient`
- [ ] Create `backend/tools/memory_tool.py` with unified `memory_read` / `memory_write`

---

## Sub-Task 6 — Sub-Agents Implementation
- **Status:** [ ] pending

### Intent
Implement all 5 domain sub-agents plus their system prompts. Each agent follows the same pattern: receive structured input, call tools (RAG, memory, calculator), build an augmented prompt, call Granite, parse structured output, and attach XAI metadata.

### Expected Outcomes
- `BaseAgent` abstract class enforces consistent interface across all agents
- All 5 agents can be invoked independently with a typed input and return a typed `AgentOutput`
- Every output includes a populated `xai_metadata` block per the architecture plan
- Prompts are stored separately in `backend/llm/prompts/` for maintainability

### Files to Create
```
backend/agents/base_agent.py
backend/agents/market_intel.py
backend/agents/business_model.py
backend/agents/financial_model.py
backend/agents/legal_risk.py
backend/agents/pitch_writer.py
backend/tools/calculator_tool.py
backend/tools/web_search_tool.py
backend/tools/chart_tool.py
backend/tools/document_formatter.py
backend/tools/explainability_tool.py
backend/llm/prompts/market_intel.py
backend/llm/prompts/business_model.py
backend/llm/prompts/financial_model.py
backend/llm/prompts/legal_risk.py
backend/llm/prompts/pitch_writer.py
backend/llm/prompts/orchestrator.py
```

### BaseAgent Design
```python
# backend/agents/base_agent.py
class AgentOutput(BaseModel):
    agent_name: str
    section: str
    content: dict                    # structured domain output
    xai_metadata: XAIMetadata
    token_usage: TokenUsage

class XAIMetadata(BaseModel):
    agent: str
    model: str
    reasoning_steps: list[str]
    sources: list[SourceCitation]
    assumptions: list[str]
    confidence_level: Literal["high", "medium", "low"]
    disclaimer: str

class BaseAgent(ABC):
    @abstractmethod
    async def run(self, inputs: dict, session_id: str, project_id: str) -> AgentOutput:
        ...
    async def _call_llm(self, prompt: str, **kwargs) -> str: ...
    async def _retrieve(self, query: str, corpus: str) -> RagResult: ...
    async def _read_memory(self, session_id: str, project_id: str) -> MemoryReadResult: ...
    def _build_xai_metadata(self, ...) -> XAIMetadata: ...
```

### Agent Input/Output Schemas

**MarketIntelAgent**
```python
Input:  { idea_summary, industry, geography, target_segment, keywords }
Output content: {
    tam_estimate, sam_estimate, som_estimate,
    competitor_matrix: [{ name, description, strengths, weaknesses }],
    market_trends: [str],
    customer_persona: { name, demographics, pain_points, jobs_to_be_done }
}
```

**BusinessModelAgent**
```python
Input:  { idea_summary, market_intel_output, stage }
Output content: {
    bmc: { key_partners, key_activities, key_resources, value_propositions,
           customer_relationships, channels, customer_segments,
           cost_structure, revenue_streams },
    recommended_revenue_model: str,
    pricing_tiers: [{ tier_name, price, features }]
}
```

**FinancialModelAgent**
```python
Input:  { revenue_model, pricing, market_size_sam, geography }
Output content: {
    assumptions: { cac, ltv, monthly_churn, growth_rate_mo, avg_ticket },
    projections_3yr: [{ year, revenue, costs, ebitda, headcount }],
    break_even_month: int,
    funding_ask: { amount, runway_months, use_of_funds: dict }
}
```

**LegalRiskAgent**
```python
Input:  { industry, geography, business_model_type }
Output content: {
    recommended_entity: str,
    entity_rationale: str,
    regulatory_risks: [{ risk, severity, mitigation }],
    ip_checklist: [str],
    key_licenses: [str],
    disclaimer: str
}
```

**PitchWriterAgent**
```python
Input:  { idea_summary, market_intel, business_model, financial_model, legal_risk }
Output content: {
    one_liner: str,
    executive_summary: str,
    pitch_slides: [
        { slide_number, title, narrative, talking_points: [str], source_agents: [str] }
    ]  # 10 slides
}
```

### Tools to Create Alongside Agents

**calculator_tool.py**
- Accepts a Python expression string with named variables
- Evaluates safely (no `eval` on raw strings — use `numexpr` or manual formula parser)
- Returns numeric result + formula string for XAI

**web_search_tool.py**
- Mock implementation for prototype (returns hardcoded snippets based on query keywords)
- Real implementation stub that can be wired to SerpAPI via env var

**chart_tool.py**
- Accepts structured data (labels + values)
- Returns Chart.js-compatible JSON for frontend rendering

**document_formatter.py**
- Accepts all agent outputs
- Returns a single `BlueprintDocument` dict with metadata + all sections

**explainability_tool.py**
- Accepts agent name, sources list, reasoning steps, assumptions
- Returns a fully populated `XAIMetadata` object

### Prompt Engineering Guidelines
Each prompt file exports one `build_prompt(inputs: dict) -> str` function.
Prompts follow IBM Granite's instruction format:
```
<|system|>
You are an expert {domain} analyst for startups...
<|user|>
{task_description}

Context from knowledge base:
{rag_context}

Input:
{structured_input_json}

Respond in the following JSON format:
{output_schema}
<|assistant|>
```

### Todo List
- [ ] Create `backend/agents/base_agent.py` with `BaseAgent`, `AgentOutput`, `XAIMetadata` Pydantic models
- [ ] Create `backend/llm/prompts/market_intel.py` with full system + user prompt
- [ ] Create `backend/llm/prompts/business_model.py`
- [ ] Create `backend/llm/prompts/financial_model.py`
- [ ] Create `backend/llm/prompts/legal_risk.py`
- [ ] Create `backend/llm/prompts/pitch_writer.py`
- [ ] Create `backend/llm/prompts/orchestrator.py` (intent parsing prompt)
- [ ] Create `backend/tools/calculator_tool.py` with safe formula evaluation
- [ ] Create `backend/tools/web_search_tool.py` (mock + stub)
- [ ] Create `backend/tools/chart_tool.py`
- [ ] Create `backend/tools/document_formatter.py`
- [ ] Create `backend/tools/explainability_tool.py`
- [ ] Create `backend/agents/market_intel.py` implementing `MarketIntelAgent`
- [ ] Create `backend/agents/business_model.py` implementing `BusinessModelAgent`
- [ ] Create `backend/agents/financial_model.py` implementing `FinancialModelAgent`
- [ ] Create `backend/agents/legal_risk.py` implementing `LegalRiskAgent`
- [ ] Create `backend/agents/pitch_writer.py` implementing `PitchWriterAgent`

---

## Sub-Task 7 — Agent Orchestrator (LangGraph)
- **Status:** [ ] pending

### Intent
Build the `OrchestratorAgent` as a LangGraph `StateGraph`. The graph nodes map to the orchestrator state machine from the architecture plan. The graph enforces agent dependencies, emits SSE progress events at each node transition, and produces the final `BlueprintDocument`.

### Expected Outcomes
- `OrchestratorAgent.run()` accepts an idea + preferences and returns a complete `BlueprintDocument`
- `OrchestratorAgent.stream()` is an async generator that yields `SSEEvent` objects at each step (for the `/generate` endpoint)
- Dependency order enforced: Market Intel → Business Model → [Financial Model ∥ Legal Risk] → Pitch Writer
- Failed agent nodes retry once with a simplified prompt before the orchestrator marks that section as `error`
- All agent run records saved to Cloudant via `CloudantClient`

### Files to Create
```
backend/agents/orchestrator.py
backend/utils/logger.py
backend/utils/telemetry.py
backend/utils/validators.py
```

### LangGraph State Schema
```python
class OrchestratorState(TypedDict):
    # Inputs
    session_id: str
    project_id: str
    user_id: str
    idea_summary: str
    requested_sections: list[str]
    preferences: dict

    # Parsed intent
    parsed_intent: ParsedIntent | None    # industry, stage, geography, etc.

    # Agent outputs (None until that agent completes)
    market_intel: AgentOutput | None
    business_model: AgentOutput | None
    financial_model: AgentOutput | None
    legal_risk: AgentOutput | None
    pitch_narrative: AgentOutput | None

    # Orchestration state
    completed_sections: list[str]
    failed_sections: list[str]
    sse_events: list[SSEEvent]            # accumulated for streaming

    # Final output
    blueprint: BlueprintDocument | None
    run_id: str
```

### LangGraph Node Definitions
```
parse_intent_node         → calls Granite with orchestrator prompt to extract ParsedIntent
market_intel_node         → invokes MarketIntelAgent
business_model_node       → invokes BusinessModelAgent (waits on market_intel)
financial_model_node      → invokes FinancialModelAgent (waits on business_model)
legal_risk_node           → invokes LegalRiskAgent (can run after business_model)
pitch_writer_node         → invokes PitchWriterAgent (waits on all 4 above)
aggregate_node            → calls DocumentFormatter, assembles BlueprintDocument
persist_node              → saves to Cloudant, caches in Redis, uploads PDF to COS
```

### Graph Edges (Dependency Enforcement)
```python
graph.add_edge(START, "parse_intent")
graph.add_edge("parse_intent", "market_intel")
graph.add_edge("market_intel", "business_model")
graph.add_edge("business_model", "financial_model")
graph.add_edge("business_model", "legal_risk")
# Both financial_model and legal_risk → pitch_writer (fan-in conditional)
graph.add_conditional_edges("financial_model", route_to_pitch_or_wait)
graph.add_conditional_edges("legal_risk", route_to_pitch_or_wait)
graph.add_edge("pitch_writer", "aggregate")
graph.add_edge("aggregate", "persist")
graph.add_edge("persist", END)
```

### SSE Event Emission Strategy
Each node function updates `state["sse_events"]` before returning:
```python
state["sse_events"].append(SSEEvent(
    event="agent_started",
    data={"agent": "MarketIntelAgent", "step": 1, "total_steps": 5}
))
```
The `/generate` API route consumes these events from the running graph via `graph.astream()`.

### Error Recovery Pattern
Each agent node is wrapped:
```python
try:
    output = await agent.run(inputs)
except Exception:
    # Retry once with simplified prompt (no RAG context)
    output = await agent.run_fallback(inputs)
    # If fallback also fails → mark section as failed, continue graph
    state["failed_sections"].append(section_name)
```

### Utils Files Design
**logger.py** — `structlog` configured with JSON output; provides `get_logger(name)` factory
**telemetry.py** — OpenTelemetry SDK setup; `FastAPIInstrumentor` + `trace.get_tracer()`
**validators.py** — `validate_idea_input(idea: str) -> None` (raises ValueError if too short/long); `sanitize_string(s: str) -> str`

### Todo List
- [ ] Create `backend/utils/logger.py` (structlog JSON logger)
- [ ] Create `backend/utils/telemetry.py` (OpenTelemetry setup)
- [ ] Create `backend/utils/validators.py` (idea input validation)
- [ ] Create `backend/agents/orchestrator.py`:
  - [ ] Define `OrchestratorState` TypedDict
  - [ ] Define `ParsedIntent`, `SSEEvent`, `BlueprintDocument` Pydantic models
  - [ ] Implement `parse_intent_node`
  - [ ] Implement all 5 agent dispatch nodes with retry wrapper
  - [ ] Implement `aggregate_node` using `DocumentFormatter`
  - [ ] Implement `persist_node` using Cloudant + Redis + COS
  - [ ] Wire `StateGraph` with all nodes and edges
  - [ ] Implement `OrchestratorAgent.run()` (non-streaming)
  - [ ] Implement `OrchestratorAgent.stream()` (async generator of SSEEvent)

---

## Sub-Task 8 — FastAPI Application & API Routes
- **Status:** [ ] pending

### Intent
Build the complete REST API layer. This is the public face of the backend. It wires together all previous sub-tasks into HTTP endpoints with authentication, rate limiting, request validation, and SSE streaming.

### Expected Outcomes
- All 14 endpoints from Section 10.2 of the architecture plan are implemented and functional
- `POST /api/v1/projects/{id}/generate` streams SSE events from the orchestrator
- JWT middleware validates IBM App ID tokens on all protected routes
- Rate limiting returns HTTP 429 with Retry-After header
- `/api/v1/health/detailed` checks all four data stores and watsonx.ai reachability
- Auto-generated OpenAPI docs at `/docs` fully describe all endpoints

### Files to Create
```
backend/main.py                             (full implementation, replaces stub)
backend/api/schemas/project.py
backend/api/schemas/blueprint.py
backend/api/schemas/chat.py
backend/api/middleware/auth.py
backend/api/middleware/rate_limit.py
backend/api/routes/health.py
backend/api/routes/projects.py
backend/api/routes/blueprints.py
backend/api/routes/chat.py
```

### Pydantic Schemas

**project.py**
```python
class CreateProjectRequest(BaseModel):
    project_name: str = Field(..., min_length=3, max_length=100)
    idea_summary: str = Field(..., min_length=20, max_length=2000)
    industry: str
    stage: Literal["idea", "mvp", "growth", "scale"]
    geography: str
    preferences: dict = {}

class UpdateProjectRequest(BaseModel):
    project_name: str | None = None
    idea_summary: str | None = None
    preferences: dict | None = None

class ProjectResponse(BaseModel):
    project_id: str
    project_name: str
    idea_summary: str
    industry: str
    stage: str
    geography: str
    status: str
    created_at: str
    updated_at: str
```

**blueprint.py**
```python
class GenerateRequest(BaseModel):
    sections: list[Literal["market_intel","business_model","financial_model","legal_risk","pitch_narrative"]]
    preferences: dict = {}

class BlueprintSectionResponse(BaseModel):
    section: str
    content: dict
    xai_metadata: dict

class BlueprintResponse(BaseModel):
    blueprint_id: str
    version: int
    project_id: str
    created_at: str
    sections: dict[str, BlueprintSectionResponse]
    download_url: str | None = None

class SSEEvent(BaseModel):
    event: str
    data: dict
```

**chat.py**
```python
class ChatRequest(BaseModel):
    session_id: str
    message: str = Field(..., min_length=1, max_length=1000)

class ChatResponse(BaseModel):
    session_id: str
    message: str
    refined_sections: list[str]
```

### Middleware Design

**auth.py** — IBM App ID JWT Middleware
```python
class IBMAppIDMiddleware(BaseHTTPMiddleware):
    # Skip: /health, /docs, /openapi.json
    # Validate: Authorization: Bearer <token>
    # Fetch JWKS from APPID_JWKS_URI (cached 1h in Redis)
    # Decode + verify JWT: issuer, audience, expiry
    # Inject request.state.user_id from sub claim
    # Return 401 if invalid
```

**rate_limit.py** — Redis Rate Limiter
```python
class RateLimitMiddleware(BaseHTTPMiddleware):
    # Skip: /health, /docs
    # Key: ratelimit:{user_id}:{path}
    # Sliding window: RATE_LIMIT_PER_MINUTE requests/minute
    # Return 429 with Retry-After header if exceeded
```

### Route Implementations

**health.py**
```python
GET /api/v1/health         → { status: "ok" }
GET /api/v1/health/detailed → {
    status: "ok|degraded",
    checks: {
        cloudant: bool, milvus: bool, redis: bool, cos: bool, watsonx: bool
    }
}
```

**projects.py**
```python
GET    /api/v1/projects              → list[ProjectResponse]
POST   /api/v1/projects              → ProjectResponse (201)
GET    /api/v1/projects/{id}         → ProjectResponse
PUT    /api/v1/projects/{id}         → ProjectResponse
DELETE /api/v1/projects/{id}         → 204
```
- All routes extract `user_id` from `request.state.user_id`
- `GET /projects` queries Cloudant for `user_id == current user`
- `DELETE` sets status to "archived" (soft delete)

**blueprints.py**
```python
POST   /api/v1/projects/{id}/generate
    → EventSourceResponse streaming SSEEvents from orchestrator.stream()

GET    /api/v1/projects/{id}/blueprints/latest
    → BlueprintResponse (from Redis cache or Cloudant)

GET    /api/v1/projects/{id}/blueprints/{version}
    → BlueprintResponse (from Cloudant)

GET    /api/v1/projects/{id}/blueprints/export
    → { download_url: str }   (COS presigned URL, 1h expiry)

GET    /api/v1/projects/{id}/blueprints/{version}/explain/{section}
    → XAIMetadata dict
```
- `/generate` uses `sse-starlette`'s `EventSourceResponse`
- Ownership check: verify `project.user_id == request.state.user_id` before proceeding
- Rate limit `/generate` separately at 5 requests/hour

**chat.py**
```python
POST   /api/v1/projects/{id}/chat
    → EventSourceResponse streaming refined section output

# Chat flow:
# 1. Add user message to ConversationMemory
# 2. Load project context from ProjectMemory
# 3. Determine which section is being refined from message
# 4. Re-invoke the relevant agent with updated context
# 5. Save refined output to project memory as new version
# 6. Stream SSE events back
```

### main.py Structure
```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: connect DB clients, ensure Milvus collection, warm JWKS cache
    yield
    # Shutdown: close connections

app = FastAPI(
    title="VentureForge AI API",
    version="1.0.0",
    lifespan=lifespan
)
app.add_middleware(CORSMiddleware, ...)
app.add_middleware(IBMAppIDMiddleware)
app.add_middleware(RateLimitMiddleware)

app.include_router(health_router, prefix="/api/v1")
app.include_router(projects_router, prefix="/api/v1", tags=["projects"])
app.include_router(blueprints_router, prefix="/api/v1", tags=["blueprints"])
app.include_router(chat_router, prefix="/api/v1", tags=["chat"])
```

### Dependency Injection Pattern
```python
# Used in routes to inject clients
async def get_cloudant() -> CloudantClient: ...
async def get_redis() -> RedisClient: ...
async def get_orchestrator() -> OrchestratorAgent: ...

# Route signature example:
@router.post("/{project_id}/generate")
async def generate_blueprint(
    project_id: str,
    body: GenerateRequest,
    request: Request,
    cloudant: CloudantClient = Depends(get_cloudant),
    orchestrator: OrchestratorAgent = Depends(get_orchestrator)
): ...
```

### Todo List
- [ ] Create `backend/api/schemas/project.py` (all project Pydantic schemas)
- [ ] Create `backend/api/schemas/blueprint.py` (all blueprint + SSE schemas)
- [ ] Create `backend/api/schemas/chat.py` (chat request/response schemas)
- [ ] Create `backend/api/middleware/auth.py` (IBM App ID JWT validation)
- [ ] Create `backend/api/middleware/rate_limit.py` (Redis sliding window)
- [ ] Create `backend/api/routes/health.py` (basic + detailed health checks)
- [ ] Create `backend/api/routes/projects.py` (full CRUD)
- [ ] Create `backend/api/routes/blueprints.py` (generate SSE + get + explain)
- [ ] Create `backend/api/routes/chat.py` (SSE chat refinement)
- [ ] Create full `backend/main.py` with lifespan, middleware registration, router registration

---

## Sub-Task 9 — Tests
- **Status:** [ ] pending

### Intent
Provide unit tests for each module and one integration test for the full orchestrator pipeline. Tests use pytest + pytest-asyncio. External services are mocked.

### Files to Create
```
tests/__init__.py
tests/unit/__init__.py
tests/unit/test_watsonx_client.py
tests/unit/test_rag_pipeline.py
tests/unit/test_memory.py
tests/unit/test_agents.py
tests/unit/test_tools.py
tests/integration/__init__.py
tests/integration/test_orchestrator.py
tests/fixtures/__init__.py
tests/fixtures/sample_idea.py
```

### Testing Strategy
- **Unit tests**: All external calls (watsonx.ai, Milvus, Redis, Cloudant) mocked with `unittest.mock.AsyncMock`
- **Integration test**: Uses a `MockWatsonxClient` that returns deterministic fixture responses; real in-memory Redis via `fakeredis`; real Milvus Lite (no Docker needed) for a true retrieval test
- **Fixtures**: A single sample startup idea (`EduSpark — AI tutoring for rural India`) used consistently across all tests

### Todo List
- [ ] Create `tests/fixtures/sample_idea.py` with test idea and expected output shapes
- [ ] Create `tests/unit/test_watsonx_client.py`
- [ ] Create `tests/unit/test_rag_pipeline.py`
- [ ] Create `tests/unit/test_memory.py`
- [ ] Create `tests/unit/test_agents.py`
- [ ] Create `tests/unit/test_tools.py`
- [ ] Create `tests/integration/test_orchestrator.py`

---

## File Count Summary

| Layer | Files |
|---|---|
| Config & scaffold | 20 |
| LLM client | 1 |
| DB clients | 4 |
| RAG pipeline | 4 + 1 script + 6 KB files |
| Memory | 3 |
| Tools | 7 |
| Agents + prompts | 6 + 6 |
| Orchestrator + utils | 4 |
| API layer | 10 |
| Tests | 10 |
| **Total** | **~82 files** |

---

## Context for Implementation Mode

When implementing in agent mode:
1. Process one sub-task at a time in numbered order
2. Each sub-task reads this plan file for context
3. Do not start ST-N+1 until ST-N is verified complete
4. After each sub-task, update its Status from `[ ] pending` to `[x] done`
5. The IBM watsonx.ai API key will be needed starting ST-2 — all calls can be conditionally mocked if `APP_ENV=test`
6. Milvus requires Docker to be running for ST-3 onward local tests
