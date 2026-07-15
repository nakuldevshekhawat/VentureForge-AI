"""
VentureForge AI — FinancialModelAgent
Generates 3-year P&L projections, unit economics, and funding recommendations.
"""
from __future__ import annotations

import logging
from typing import Any

from backend.agents.base_agent import AgentOutput, BaseAgent

logger = logging.getLogger(__name__)


class FinancialModelAgent(BaseAgent):
    AGENT_NAME = "FinancialModelAgent"
    SECTION = "financial_model"

    async def run(
        self,
        inputs: dict[str, Any],
        session_id: str,
        project_id: str,
    ) -> AgentOutput:
        from backend.llm.prompts.financial_model import build_prompt

        logger.info("FinancialModelAgent started for project %s", project_id)

        # 1. RAG: financial benchmarks
        bm_content = inputs.get("business_model_output", {})
        if isinstance(bm_content, dict) and "content" in bm_content:
            bm_content = bm_content["content"]

        revenue_model = bm_content.get("recommended_revenue_model", "SaaS Subscription")
        query = (
            f"{revenue_model} unit economics CAC LTV churn rate financial benchmarks "
            f"{inputs.get('industry', '')} startup {inputs.get('geography', 'India')}"
        )
        rag_result = await self._retrieve(query, corpus_type="financial_benchmarks", top_k=5)

        # 2. Extract SAM from market intel
        mi_output = inputs.get("market_intel_output", {})
        mi_content = mi_output.get("content", mi_output) if mi_output else {}
        sam_estimate = mi_content.get("sam_estimate", {}).get("value", "Unknown")

        # 3. Build prompt and call LLM
        prompt_inputs = {
            **inputs,
            "rag_context": rag_result.context_text,
            "sam_estimate": sam_estimate,
        }
        prompt = build_prompt(prompt_inputs)
        text, usage = await self._call_llm(prompt, max_tokens=2048, temperature=0.2)
        content = self._parse_json_response(text)

        # 4. XAI — surface all assumptions
        assumptions_dict = content.get("assumptions", {})
        assumptions_list = [
            f"Monthly growth rate Year 1: {assumptions_dict.get('monthly_growth_rate_yr1', 'assumed')}",
            f"CAC: {assumptions_dict.get('cac', 'assumed from benchmarks')}",
            f"LTV:CAC Ratio: {assumptions_dict.get('ltv_cac_ratio', 'calculated')}",
            f"Gross Margin: {assumptions_dict.get('gross_margin_percent', 'assumed from industry benchmarks')}",
            f"Monthly Churn: {assumptions_dict.get('monthly_churn_rate', 'assumed')}",
            "Projections are estimates based on industry benchmarks; actual results will vary",
        ]
        reasoning_steps = [
            f"Retrieved {rag_result.chunks_retrieved} financial benchmark chunks for {revenue_model} model",
            "Applied unit economics framework: CAC, LTV, Gross Margin, Churn",
            f"Built 3-year projection using {revenue_model} revenue model",
            "Calculated break-even based on fixed cost assumptions",
            "Derived funding recommendation from runway and milestone analysis",
        ]
        xai = self._build_xai_metadata(rag_result, reasoning_steps, assumptions_list, "medium")

        logger.info("FinancialModelAgent completed for project %s", project_id)
        return AgentOutput(
            agent_name=self.AGENT_NAME,
            section=self.SECTION,
            content=content,
            xai_metadata=xai,
            token_usage=usage,
        )
