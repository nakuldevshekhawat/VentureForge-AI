"""
VentureForge AI — Chat Routes
Conversational refinement of blueprint sections via SSE streaming.
"""
from __future__ import annotations

import json
import logging
from typing import AsyncGenerator

from fastapi import APIRouter, Depends, HTTPException, Request
from sse_starlette.sse import EventSourceResponse

from backend.api.schemas.chat import ChatRequest
from backend.db.cloudant_client import CloudantClient, get_cloudant_client

logger = logging.getLogger(__name__)
router = APIRouter()

# Keywords that hint which agent to re-invoke for targeted refinement
SECTION_KEYWORDS: dict[str, list[str]] = {
    "market_intel": ["market", "competitor", "tam", "sam", "customers", "persona", "trends"],
    "business_model": ["business model", "revenue", "pricing", "bmc", "canvas", "gtm", "go-to-market"],
    "financial_model": ["financial", "projection", "burn", "cac", "ltv", "funding", "raise", "budget"],
    "legal_risk": ["legal", "entity", "incorporate", "risk", "compliance", "ip", "patent", "trademark"],
    "pitch_narrative": ["pitch", "slide", "investor", "narrative", "deck", "story", "ask"],
}


def _infer_section(message: str) -> str | None:
    """Heuristically determine which section a chat message is about."""
    lower = message.lower()
    for section, keywords in SECTION_KEYWORDS.items():
        if any(kw in lower for kw in keywords):
            return section
    return None


def _get_user_id(request: Request) -> str:
    return getattr(request.state, "user_id", "dev-user-001")


@router.post("/projects/{project_id}/chat")
async def chat_refine(
    project_id: str,
    body: ChatRequest,
    request: Request,
    cloudant: CloudantClient = Depends(get_cloudant_client),
):
    """
    Conversational blueprint refinement.
    Accepts a natural language refinement request and re-invokes the relevant agent.
    Returns SSE stream of progress events + updated section output.
    """
    user_id = _get_user_id(request)
    project_doc = await cloudant.get_project(project_id)
    if not project_doc or project_doc.get("user_id") != user_id:
        raise HTTPException(status_code=404, detail="Project not found")

    # Persist user message to conversation memory
    from backend.memory.conversation_memory import ConversationMemory

    conv_memory = ConversationMemory()
    await conv_memory.add_message(body.session_id, role="user", content=body.message)

    # Determine which section to refine
    target_section = _infer_section(body.message)

    async def event_generator() -> AsyncGenerator[dict, None]:
        from backend.agents.orchestrator import OrchestratorAgent, _run_agent_with_retry
        from backend.memory.project_memory import ProjectMemory

        yield {"event": "chat_started", "data": json.dumps({
            "session_id": body.session_id,
            "inferred_section": target_section or "general",
            "message": "Processing your refinement request..."
        })}

        # Load current project context
        pm = ProjectMemory()
        project_context = await pm.get_full_context(project_id)
        latest_bp = await pm.get_latest_blueprint(project_id)

        if target_section and latest_bp:
            # Re-invoke the specific agent with updated context
            intent = project_context.get("parsed_intent", {})
            inputs = {
                "idea_summary": project_context.get("idea_summary", ""),
                "industry": project_context.get("industry", ""),
                "geography": project_context.get("geography", "India"),
                "stage": project_context.get("stage", "idea"),
                "user_refinement_request": body.message,
                # Pass existing sections as context
                **(latest_bp.sections if latest_bp else {}),
            }

            agent_class_map = {
                "market_intel": "backend.agents.market_intel.MarketIntelAgent",
                "business_model": "backend.agents.business_model.BusinessModelAgent",
                "financial_model": "backend.agents.financial_model.FinancialModelAgent",
                "legal_risk": "backend.agents.legal_risk.LegalRiskAgent",
                "pitch_narrative": "backend.agents.pitch_writer.PitchWriterAgent",
            }

            agent_path = agent_class_map.get(target_section)
            if agent_path:
                import importlib
                module_path, class_name = agent_path.rsplit(".", 1)
                module = importlib.import_module(module_path)
                agent_class = getattr(module, class_name)

                yield {"event": "agent_started", "data": json.dumps({
                    "agent": class_name,
                    "section": target_section,
                    "message": f"Refining {target_section.replace('_', ' ')}..."
                })}

                output, error = await _run_agent_with_retry(
                    agent_class, inputs, body.session_id, project_id
                )

                if output:
                    # Save as new blueprint version
                    existing_sections = latest_bp.sections if latest_bp else {}
                    updated_sections = {**existing_sections, target_section: output}
                    new_version = await pm.save_blueprint_version(project_id, updated_sections)

                    # Persist assistant response to memory
                    section_content = output.get("content", {})
                    response_summary = f"I've refined the {target_section.replace('_', ' ')} section. Key update: {str(list(section_content.values())[0])[:200] if section_content else 'Updated successfully'}"
                    await conv_memory.add_message(body.session_id, role="assistant", content=response_summary)

                    yield {"event": "section_updated", "data": json.dumps({
                        "section": target_section,
                        "blueprint_version": new_version,
                        "output": output,
                    })}
                else:
                    yield {"event": "error", "data": json.dumps({
                        "message": f"Failed to refine {target_section}: {error}",
                        "recoverable": True
                    })}
        else:
            # General question — respond with context from memory
            from backend.llm.watsonx_client import get_watsonx_client
            from backend.memory.conversation_memory import ConversationMemory

            context = await conv_memory.get_context(body.session_id)
            prompt = f"""<|system|>
You are VentureForge AI, a startup advisor. Answer the founder's question based on their project context.
<|user|>
Project: {project_context.get('idea_summary', 'startup')}
Conversation context: {context.format_for_prompt()}
Question: {body.message}
<|assistant|>"""

            client = get_watsonx_client()
            result = await client.generate(prompt, max_tokens=500, temperature=0.5)
            await conv_memory.add_message(body.session_id, role="assistant", content=result.text)

            yield {"event": "chat_response", "data": json.dumps({
                "session_id": body.session_id,
                "response": result.text,
            })}

        yield {"event": "chat_done", "data": json.dumps({"session_id": body.session_id})}

    return EventSourceResponse(event_generator())
