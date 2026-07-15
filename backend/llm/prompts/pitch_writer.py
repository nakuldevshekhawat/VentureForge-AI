"""
VentureForge AI — Pitch Writer Prompts
System and user prompts for PitchWriterAgent.
"""
from __future__ import annotations

import json

SYSTEM_PROMPT = """\
You are an expert startup pitch coach and storyteller who has helped hundreds of
founders raise funding. You craft compelling investor narratives that combine
data-driven insights with emotional storytelling. You know what makes investors
say yes — a credible team, a large market, a clear problem, a differentiated
solution, and strong traction or a compelling vision.
You always respond in valid JSON format."""

USER_PROMPT_TEMPLATE = """\
<|system|>
{system_prompt}
<|user|>
Write a comprehensive investor pitch deck narrative for this startup.

STARTUP IDEA:
{idea_summary}

MARKET INTELLIGENCE SUMMARY:
{market_summary}

BUSINESS MODEL SUMMARY:
{biz_model_summary}

FINANCIAL HIGHLIGHTS:
{financial_summary}

LEGAL STRUCTURE:
{legal_summary}

PITCH FRAMEWORKS CONTEXT:
{rag_context}

Write the pitch narrative in the following JSON format exactly:
{{
  "one_liner": "<Company Name: One sentence that captures what you do, for whom, and the outcome — max 15 words>",
  "tagline": "<A punchy 4-8 word tagline>",
  "executive_summary": "<3-4 paragraph executive summary covering: problem, solution, market, traction/vision, team, ask>",
  "pitch_slides": [
    {{
      "slide_number": 1,
      "title": "Cover",
      "narrative": "<Full narrative text for this slide>",
      "talking_points": ["<key point 1>", "<key point 2>"],
      "source_agents": ["<which agent's output informed this slide>"]
    }},
    {{
      "slide_number": 2,
      "title": "Problem",
      "narrative": "<Full narrative for problem slide>",
      "talking_points": ["<point 1>", "<point 2>", "<point 3>"],
      "source_agents": ["market_intel"]
    }},
    {{
      "slide_number": 3,
      "title": "Solution",
      "narrative": "<>",
      "talking_points": ["<>", "<>"],
      "source_agents": ["business_model"]
    }},
    {{
      "slide_number": 4,
      "title": "Market Opportunity",
      "narrative": "<>",
      "talking_points": ["<>", "<>", "<>"],
      "source_agents": ["market_intel"]
    }},
    {{
      "slide_number": 5,
      "title": "Product / How It Works",
      "narrative": "<>",
      "talking_points": ["<>", "<>"],
      "source_agents": ["business_model"]
    }},
    {{
      "slide_number": 6,
      "title": "Business Model",
      "narrative": "<>",
      "talking_points": ["<>", "<>", "<>"],
      "source_agents": ["business_model", "financial_model"]
    }},
    {{
      "slide_number": 7,
      "title": "Traction / Vision",
      "narrative": "<>",
      "talking_points": ["<>", "<>"],
      "source_agents": ["market_intel", "financial_model"]
    }},
    {{
      "slide_number": 8,
      "title": "Team",
      "narrative": "<>",
      "talking_points": ["<>", "<>"],
      "source_agents": []
    }},
    {{
      "slide_number": 9,
      "title": "Financials",
      "narrative": "<>",
      "talking_points": ["<>", "<>", "<>"],
      "source_agents": ["financial_model"]
    }},
    {{
      "slide_number": 10,
      "title": "The Ask",
      "narrative": "<>",
      "talking_points": ["<>", "<>", "<>"],
      "source_agents": ["financial_model", "legal_risk"]
    }}
  ],
  "investor_qa_prep": [
    {{
      "question": "<likely investor question>",
      "suggested_answer": "<how to answer it>"
    }}
  ]
}}
<|assistant|>
"""


def build_prompt(inputs: dict) -> str:
    def _extract_content(output: dict | None) -> dict:
        if not output:
            return {}
        return output.get("content", output)

    mi = _extract_content(inputs.get("market_intel"))
    bm = _extract_content(inputs.get("business_model"))
    fm = _extract_content(inputs.get("financial_model"))
    lr = _extract_content(inputs.get("legal_risk"))

    market_summary = (
        f"TAM: {mi.get('tam_estimate', {}).get('value', 'N/A')} | "
        f"SAM: {mi.get('sam_estimate', {}).get('value', 'N/A')} | "
        f"Growth: {mi.get('market_growth_rate', 'N/A')} | "
        f"Trends: {', '.join(mi.get('market_trends', [])[:2])}"
    ) if mi else "Market data not available."

    biz_model_summary = (
        f"Model: {bm.get('recommended_revenue_model', 'N/A')} | "
        f"Top value prop: {(bm.get('bmc', {}).get('value_propositions', ['N/A'])[:1] or ['N/A'])[0]}"
    ) if bm else "Business model not available."

    proj = fm.get("projections_3yr", [{}])
    yr3 = proj[2] if len(proj) > 2 else {}
    financial_summary = (
        f"Year 3 Revenue: {yr3.get('annual_revenue', 'N/A')} | "
        f"Year 3 ARR: {yr3.get('arr_end_of_year', 'N/A')} | "
        f"Funding Ask: {fm.get('funding_recommendation', {}).get('amount', 'N/A')}"
    ) if fm else "Financial projections not available."

    legal_summary = (
        f"Entity: {lr.get('recommended_entity', 'N/A')} | "
        f"Key risks: {len(lr.get('regulatory_risks', []))} identified"
    ) if lr else "Legal analysis not available."

    return USER_PROMPT_TEMPLATE.format(
        system_prompt=SYSTEM_PROMPT,
        idea_summary=inputs.get("idea_summary", ""),
        market_summary=market_summary,
        biz_model_summary=biz_model_summary,
        financial_summary=financial_summary,
        legal_summary=legal_summary,
        rag_context=inputs.get("rag_context", "No pitch context available."),
    )
