"""
VentureForge AI — PitchWriterAgent
Synthesizes all prior agent outputs into a 10-slide investor pitch narrative.
Runs last — depends on all other agents completing successfully.
"""
from __future__ import annotations

import logging
from typing import Any

from backend.agents.base_agent import AgentOutput, BaseAgent

logger = logging.getLogger(__name__)


class PitchWriterAgent(BaseAgent):
    AGENT_NAME = "PitchWriterAgent"
    SECTION = "pitch_narrative"

    async def run(
        self,
        inputs: dict[str, Any],
        session_id: str,
        project_id: str,
    ) -> AgentOutput:
        from backend.llm.prompts.pitch_writer import build_prompt

        logger.info("PitchWriterAgent started for project %s", project_id)

        # 1. RAG: pitch examples and startup playbooks
        query = (
            f"investor pitch deck structure storytelling problem solution market traction ask "
            f"{inputs.get('industry', '')} startup"
        )
        rag_pitch = await self._retrieve(query, corpus_type="pitch_examples", top_k=3)
        rag_playbooks = await self._retrieve(
            "fundraising narrative investor storytelling", corpus_type="startup_playbooks", top_k=2
        )

        combined_context = (
            f"=== Pitch Deck Frameworks ===\n{rag_pitch.context_text}\n\n"
            f"=== Startup Playbooks ===\n{rag_playbooks.context_text}"
        )
        combined_citations = rag_pitch.citations + rag_playbooks.citations

        # 2. Build prompt with all prior agent outputs
        prompt_inputs = {
            **inputs,
            "rag_context": combined_context,
        }
        prompt = build_prompt(prompt_inputs)
        text, usage = await self._call_llm(prompt, max_tokens=3000, temperature=0.5)
        content = self._parse_json_response(text)

        # 3. XAI — map each slide back to source agent
        slide_count = len(content.get("pitch_slides", []))
        reasoning_steps = [
            f"Synthesized outputs from {len([k for k in inputs if k.endswith('_output') or k.endswith('_intel') or k in ('market_intel', 'business_model', 'financial_model', 'legal_risk')])} prior agent analyses",
            f"Retrieved {rag_pitch.chunks_retrieved} pitch framework chunks for narrative structure",
            f"Applied 10-slide investor pitch structure: Problem → Solution → Market → Product → Model → Traction → Team → Financials → Competition → Ask",
            f"Generated {slide_count} slides with talking points and source attributions",
            "Crafted one-liner and executive summary for investor outreach",
        ]
        assumptions = [
            "Pitch narrative assumes a seed-stage fundraise unless specified otherwise",
            "Team slide requires founder details to be populated by the user",
            "Traction slide narrative is forward-looking if no current metrics were provided",
        ]

        from backend.tools.rag_tool import RagResult
        merged_rag = RagResult(
            context_text=combined_context,
            citations=combined_citations,
            chunks_retrieved=rag_pitch.chunks_retrieved + rag_playbooks.chunks_retrieved,
        )
        xai = self._build_xai_metadata(merged_rag, reasoning_steps, assumptions, "medium")

        logger.info("PitchWriterAgent completed for project %s (%d slides)", project_id, slide_count)
        return AgentOutput(
            agent_name=self.AGENT_NAME,
            section=self.SECTION,
            content=content,
            xai_metadata=xai,
            token_usage=usage,
        )
