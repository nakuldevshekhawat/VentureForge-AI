"""
VentureForge AI — LegalRiskAgent
Identifies regulatory risks, recommends entity structure, and IP checklist.
"""
from __future__ import annotations

import logging
from typing import Any

from backend.agents.base_agent import AgentOutput, BaseAgent

logger = logging.getLogger(__name__)


class LegalRiskAgent(BaseAgent):
    AGENT_NAME = "LegalRiskAgent"
    SECTION = "legal_risk"

    DISCLAIMER = (
        "This analysis is for informational purposes only and does not constitute "
        "legal advice. Consult a qualified legal professional before making any "
        "legal, regulatory, or entity structure decisions."
    )

    async def run(
        self,
        inputs: dict[str, Any],
        session_id: str,
        project_id: str,
    ) -> AgentOutput:
        from backend.llm.prompts.legal_risk import build_prompt

        logger.info("LegalRiskAgent started for project %s", project_id)

        # 1. RAG: legal and regulatory corpus
        query = (
            f"startup legal requirements entity type {inputs.get('geography', 'India')} "
            f"{inputs.get('industry', '')} regulation compliance"
        )
        rag_result = await self._retrieve(query, corpus_type="legal_regulatory", top_k=5)

        # 2. Build prompt and call LLM
        prompt_inputs = {
            **inputs,
            "rag_context": rag_result.context_text,
        }
        prompt = build_prompt(prompt_inputs)
        text, usage = await self._call_llm(prompt, max_tokens=1800, temperature=0.2)
        content = self._parse_json_response(text)

        # Ensure disclaimer is always present
        content["disclaimer"] = self.DISCLAIMER

        # 3. XAI
        risk_count = len(content.get("regulatory_risks", []))
        high_risks = [r for r in content.get("regulatory_risks", []) if r.get("severity") == "high"]

        reasoning_steps = [
            f"Retrieved {rag_result.chunks_retrieved} legal/regulatory knowledge base chunks for {inputs.get('geography', 'India')}",
            f"Identified {risk_count} regulatory risk areas for {inputs.get('industry', '')} sector",
            f"Recommended {content.get('recommended_entity', 'entity')} based on funding plans and geography",
            "Generated IP checklist based on technology product best practices",
        ]
        assumptions = [
            f"Analysis based on {inputs.get('geography', 'India')} jurisdiction",
            "Regulatory landscape changes frequently; verify current requirements with legal counsel",
            f"Entity recommendation assumes plans to raise VC funding" if "venture" in str(inputs).lower() else "Entity recommendation based on stated business model",
            f"{len(high_risks)} high-severity risks require immediate attention",
        ]

        confidence = "high" if rag_result.chunks_retrieved >= 3 else "medium"
        xai = self._build_xai_metadata(rag_result, reasoning_steps, assumptions, confidence)
        xai.disclaimer = self.DISCLAIMER

        logger.info("LegalRiskAgent completed for project %s", project_id)
        return AgentOutput(
            agent_name=self.AGENT_NAME,
            section=self.SECTION,
            content=content,
            xai_metadata=xai,
            token_usage=usage,
        )
