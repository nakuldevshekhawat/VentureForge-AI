"""
VentureForge AI — MarketIntelAgent
Performs market sizing, competitor analysis, and customer persona generation.
"""
from __future__ import annotations

import logging
from typing import Any

from backend.agents.base_agent import AgentOutput, BaseAgent

logger = logging.getLogger(__name__)


class MarketIntelAgent(BaseAgent):
    AGENT_NAME = "MarketIntelAgent"
    SECTION = "market_intel"

    async def run(
        self,
        inputs: dict[str, Any],
        session_id: str,
        project_id: str,
    ) -> AgentOutput:
        from backend.llm.prompts.market_intel import build_prompt

        logger.info("MarketIntelAgent started for project %s", project_id)

        # 1. Read memory context
        memory = await self._read_memory(session_id, project_id, memory_type="conversation")
        conversation_context = memory.conversation_context or ""

        # 2. RAG retrieval: market reports + competitor profiles
        query = (
            f"{inputs.get('industry', '')} market size TAM SAM competitive landscape "
            f"{inputs.get('geography', 'India')} {inputs.get('target_segment', '')}"
        )
        rag_market = await self._retrieve(query, corpus_type="market_reports", top_k=3)
        rag_competitors = await self._retrieve(
            f"{inputs.get('industry', '')} startup competitors", corpus_type="competitor_profiles", top_k=2
        )

        # Merge contexts
        combined_rag_context = (
            f"=== Market Reports ===\n{rag_market.context_text}\n\n"
            f"=== Competitor Profiles ===\n{rag_competitors.context_text}"
        )
        combined_citations = rag_market.citations + rag_competitors.citations

        # 3. Build prompt + call LLM
        prompt_inputs = {
            **inputs,
            "rag_context": combined_rag_context,
            "conversation_context": conversation_context,
        }
        prompt = build_prompt(prompt_inputs)
        text, usage = await self._call_llm(prompt, max_tokens=2048, temperature=0.3)

        # 4. Parse JSON output
        content = self._parse_json_response(text)

        # 5. Build XAI metadata
        reasoning_steps = [
            f"Retrieved {rag_market.chunks_retrieved} market report chunks for {inputs.get('industry', '')} in {inputs.get('geography', '')}",
            f"Retrieved {rag_competitors.chunks_retrieved} competitor profile chunks",
            "Applied TAM/SAM/SOM framework from retrieved market data",
            "Generated customer persona based on target segment analysis",
            f"Identified {len(content.get('competitor_matrix', []))} key competitors",
        ]
        assumptions = [
            f"Market growth rate derived from retrieved reports for {inputs.get('industry', '')} sector",
            f"SOM assumed at 1-3% of SAM in Year 3 based on industry benchmarks",
            "Customer persona is representative; validate with primary research interviews",
        ]

        # Determine confidence based on RAG retrieval quality
        avg_score = (
            sum(c.relevance_score for c in combined_citations) / len(combined_citations)
            if combined_citations else 0.0
        )
        confidence = "high" if avg_score > 0.7 else "medium" if avg_score > 0.4 else "low"

        from backend.tools.rag_tool import RagResult, Citation
        merged_rag = RagResult(
            context_text=combined_rag_context,
            citations=combined_citations,
            chunks_retrieved=rag_market.chunks_retrieved + rag_competitors.chunks_retrieved,
        )
        xai = self._build_xai_metadata(merged_rag, reasoning_steps, assumptions, confidence)

        logger.info("MarketIntelAgent completed for project %s (%d tokens)", project_id, usage.total_tokens)
        return AgentOutput(
            agent_name=self.AGENT_NAME,
            section=self.SECTION,
            content=content,
            xai_metadata=xai,
            token_usage=usage,
        )
