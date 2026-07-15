"""
VentureForge AI — BusinessModelAgent
Generates Business Model Canvas, revenue model, and pricing strategy.
"""
from __future__ import annotations

import logging
from typing import Any

from backend.agents.base_agent import AgentOutput, BaseAgent

logger = logging.getLogger(__name__)


class BusinessModelAgent(BaseAgent):
    AGENT_NAME = "BusinessModelAgent"
    SECTION = "business_model"

    async def run(
        self,
        inputs: dict[str, Any],
        session_id: str,
        project_id: str,
    ) -> AgentOutput:
        from backend.llm.prompts.business_model import build_prompt

        logger.info("BusinessModelAgent started for project %s", project_id)

        # 1. RAG: startup playbooks (BMC, revenue models, GTM)
        query = (
            f"business model canvas revenue model {inputs.get('industry', '')} "
            f"go to market strategy {inputs.get('stage', 'idea')} stage startup"
        )
        rag_result = await self._retrieve(query, corpus_type="startup_playbooks", top_k=4)

        # 2. Build prompt and call LLM
        prompt_inputs = {
            **inputs,
            "rag_context": rag_result.context_text,
        }
        prompt = build_prompt(prompt_inputs)
        text, usage = await self._call_llm(prompt, max_tokens=2048, temperature=0.3)
        content = self._parse_json_response(text)

        # 3. XAI
        reasoning_steps = [
            f"Retrieved {rag_result.chunks_retrieved} startup playbook chunks on business model frameworks",
            "Applied Business Model Canvas (9-block) framework to structure the output",
            f"Selected {content.get('recommended_revenue_model', 'subscription')} model based on industry fit",
            "Designed pricing tiers based on customer segment willingness-to-pay analysis",
        ]
        assumptions = [
            f"Revenue model suitability based on {inputs.get('industry', '')} industry benchmarks",
            "Pricing tiers represent hypothesis; A/B testing recommended post-launch",
            "GTM strategy optimized for earliest revenue with minimum team size",
        ]
        xai = self._build_xai_metadata(rag_result, reasoning_steps, assumptions, "medium")

        logger.info("BusinessModelAgent completed for project %s", project_id)
        return AgentOutput(
            agent_name=self.AGENT_NAME,
            section=self.SECTION,
            content=content,
            xai_metadata=xai,
            token_usage=usage,
        )
