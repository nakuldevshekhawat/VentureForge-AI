# VentureForge AI — API Documentation

**Base URL:** `http://localhost:8000/api/v1` (dev) · `https://ventureforge-backend.<region>.codeengine.appdomain.cloud/api/v1` (prod)

**Authentication:** `Authorization: Bearer <IBM_APP_ID_JWT>` on all protected endpoints.
In dev mode (`APPID_BYPASS=true`): use header `X-Dev-User-ID: dev-user-001` instead.

**Content type:** `application/json` (requests and responses)

**Error format:**
```json
{ "error": "error_code", "message": "Human-readable message", "trace_id": "uuid" }
```

---

## Health

### `GET /health`
Returns 200 if the process is alive.

**Response:**
```json
{ "status": "ok", "service": "ventureforge-ai" }
```

### `GET /health/detailed`
Checks all five downstream dependencies.

**Response:**
```json
{
  "status": "ok | degraded",
  "checks": {
    "milvus": true,
    "redis": true,
    "cloudant": true,
    "cos": false,
    "watsonx": true
  }
}
```

---

## Projects

### `GET /projects`
List all projects for the authenticated user.

**Response:** `200 OK`
```json
[
  {
    "project_id": "project_abc123",
    "project_name": "EduSpark AI",
    "idea_summary": "AI tutoring for rural India...",
    "industry": "edtech",
    "stage": "idea",
    "geography": "India",
    "status": "complete",
    "created_at": "2024-01-15T10:30:00Z",
    "updated_at": "2024-01-15T11:00:00Z"
  }
]
```

### `POST /projects`
Create a new project.

**Request body:**
```json
{
  "project_name": "EduSpark AI",
  "idea_summary": "An AI tutoring platform for rural India...",
  "industry": "edtech",
  "stage": "idea",
  "geography": "India",
  "preferences": {}
}
```
- `stage`: `"idea" | "mvp" | "growth" | "scale"`
- `idea_summary`: min 20 chars, max 3000 chars

**Response:** `201 Created` → `ProjectResponse`

### `GET /projects/{project_id}`
**Response:** `200 OK` → `ProjectResponse`
**Errors:** `404` if not found or not owned by user.

### `PUT /projects/{project_id}`
Update project metadata.

**Request body:** All fields optional.
```json
{ "project_name": "EduSpark AI v2", "preferences": { "tone": "formal" } }
```

### `DELETE /projects/{project_id}`
Soft-delete (archives) the project.
**Response:** `204 No Content`

---

## Blueprint Generation (SSE)

### `POST /projects/{project_id}/generate`
**Triggers multi-agent blueprint generation. Returns an SSE stream.**

**Request body:**
```json
{
  "sections": ["market_intel", "business_model", "financial_model", "legal_risk", "pitch_narrative"],
  "preferences": {},
  "session_id": "optional-uuid-for-conversation-context"
}
```

**Response:** `text/event-stream`

SSE event types:

| Event | When | Data fields |
|---|---|---|
| `agent_started` | Agent begins | `agent`, `step`, `total_steps`, `message` |
| `agent_progress` | Mid-execution | `agent`, `message` |
| `agent_complete` | Agent finishes | `agent`, `section`, `preview` |
| `agent_error` | Agent fails (recoverable) | `agent`, `message`, `recoverable: bool` |
| `blueprint_ready` | All agents done + persisted | `blueprint_id`, `project_id`, `version` |
| `error` | Fatal error | `message`, `recoverable: false` |

**Example stream:**
```
event: agent_started
data: {"agent": "MarketIntelAgent", "step": 1, "total_steps": 5, "message": "Researching market..."}

event: agent_complete
data: {"agent": "MarketIntelAgent", "section": "market_intel", "preview": "$6B TAM..."}

event: blueprint_ready
data: {"blueprint_id": "abc123", "project_id": "project_xyz", "version": 1}
```

**Rate limit:** 5 requests/minute per user (returns `429` with `Retry-After: 60` header if exceeded).

---

## Blueprint Retrieval

### `GET /projects/{project_id}/blueprints/latest`
Returns the latest blueprint version. Checks Redis cache first, falls back to Cloudant.

**Response:** `200 OK`
```json
{
  "blueprint_id": "abc123",
  "project_id": "project_xyz",
  "version": 1,
  "created_at": "2024-01-15T11:00:00Z",
  "idea_summary": "...",
  "sections": {
    "market_intel": {
      "agent_name": "MarketIntelAgent",
      "section": "market_intel",
      "content": { "tam_estimate": {...}, "competitor_matrix": [...] },
      "xai_metadata": { "reasoning_steps": [...], "sources": [...], "confidence_level": "high" },
      "token_usage": { "prompt_tokens": 800, "completion_tokens": 600, "total_tokens": 1400 }
    }
  },
  "xai_summary": {
    "agents_used": ["MarketIntelAgent", "BusinessModelAgent", ...],
    "total_sources_cited": 12,
    "overall_confidence": "medium",
    "disclaimer": "..."
  },
  "total_tokens_used": 8400,
  "generation_time_seconds": 47.3
}
```

### `GET /projects/{project_id}/blueprints/{version}`
Get a specific version (integer).

### `GET /projects/{project_id}/blueprints/export`
Get a pre-signed COS download URL for the blueprint Markdown file.

**Response:**
```json
{ "download_url": "https://s3.us-south.cloud-object-storage.appdomain.cloud/...", "version": 1 }
```
URL expires in 1 hour.

### `GET /projects/{project_id}/blueprints/{version}/explain/{section}`
Get full XAI metadata for a specific section.

`section` values: `market_intel | business_model | financial_model | legal_risk | pitch_narrative`

**Response:**
```json
{
  "agent": "MarketIntelAgent",
  "model": "ibm/granite-13b-chat-v2",
  "reasoning_steps": ["Retrieved 5 market report chunks for EdTech India"],
  "sources": [
    {
      "chunk_id": "abc123",
      "document": "India EdTech Market 2024",
      "corpus_type": "market_reports",
      "relevance_score": 0.91,
      "excerpt": "India's EdTech market is projected..."
    }
  ],
  "assumptions": ["18% CAGR based on retrieved benchmarks"],
  "confidence_level": "high",
  "disclaimer": "AI-generated — validate with domain experts."
}
```

---

## Conversational Refinement (SSE)

### `POST /projects/{project_id}/chat`
**Refine a blueprint section via natural language. Returns an SSE stream.**

**Request body:**
```json
{
  "session_id": "12345678-1234-1234-1234-123456789abc",
  "message": "Make the financial model more conservative with lower growth assumptions"
}
```

The backend infers which section to re-run based on keywords in `message`. If no section is inferred, it answers the question using Granite with conversation context.

**Response:** `text/event-stream`

| Event | Data |
|---|---|
| `chat_started` | `session_id`, `inferred_section`, `message` |
| `agent_started` | `agent`, `section`, `message` |
| `section_updated` | `section`, `blueprint_version`, `output` |
| `chat_response` | `session_id`, `response` (for general Q&A) |
| `chat_done` | `session_id` |

---

## Rate Limits

| Endpoint pattern | Limit |
|---|---|
| All endpoints | 10 requests/minute per user |
| `/generate` | 5 requests/minute per user |

**429 Response:**
```json
{ "error": "rate_limit_exceeded", "message": "Rate limit exceeded. Maximum 5 requests/minute." }
```
Headers: `Retry-After: 60`, `X-RateLimit-Limit: 5`

---

## OpenAPI Specification

Full interactive OpenAPI docs are auto-generated by FastAPI and available at:
- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`
- **JSON spec:** `http://localhost:8000/openapi.json`
