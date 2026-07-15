"""
VentureForge AI — Market Intelligence Prompts
System and user prompts for MarketIntelAgent using IBM Granite instruction format.
"""
from __future__ import annotations

SYSTEM_PROMPT = """\
You are a senior market research analyst specializing in startup ecosystems.
Your role is to analyze business ideas and provide structured market intelligence
including market sizing, competitive landscape, and customer persona analysis.
You base your analysis on the provided knowledge base context and acknowledge
your assumptions clearly. You always respond in valid JSON format."""

USER_PROMPT_TEMPLATE = """\
<|system|>
{system_prompt}
<|user|>
Analyze the following startup idea and provide comprehensive market intelligence.

STARTUP IDEA:
{idea_summary}

Industry: {industry}
Geography: {geography}
Target Segment: {target_segment}
Keywords: {keywords}

KNOWLEDGE BASE CONTEXT:
{rag_context}

CONVERSATION CONTEXT:
{conversation_context}

Provide your analysis in the following JSON format exactly:
{{
  "tam_estimate": {{
    "value": "<numeric value with unit, e.g., '$2.5B'>",
    "methodology": "<brief explanation of how you estimated this>",
    "year": "2024"
  }},
  "sam_estimate": {{
    "value": "<numeric value with unit>",
    "methodology": "<brief explanation>"
  }},
  "som_estimate": {{
    "value": "<realistic 3-year target>",
    "methodology": "<brief explanation>"
  }},
  "market_growth_rate": "<CAGR percentage with timeframe>",
  "competitor_matrix": [
    {{
      "name": "<competitor name>",
      "description": "<1-2 sentence description>",
      "strengths": ["<strength 1>", "<strength 2>"],
      "weaknesses": ["<weakness 1>", "<weakness 2>"],
      "market_position": "<leader|challenger|niche|newcomer>"
    }}
  ],
  "market_trends": [
    "<trend 1>",
    "<trend 2>",
    "<trend 3>"
  ],
  "customer_persona": {{
    "name": "<persona name>",
    "role": "<job title>",
    "demographics": "<age range, location, company size>",
    "goals": ["<goal 1>", "<goal 2>"],
    "pain_points": ["<pain 1>", "<pain 2>", "<pain 3>"],
    "jobs_to_be_done": "<the core job they are hiring this product for>",
    "willingness_to_pay": "<estimate and rationale>"
  }},
  "market_entry_timing": "<brief assessment of why now is or isn't the right time>"
}}
<|assistant|>
"""


def build_prompt(inputs: dict) -> str:
    return USER_PROMPT_TEMPLATE.format(
        system_prompt=SYSTEM_PROMPT,
        idea_summary=inputs.get("idea_summary", ""),
        industry=inputs.get("industry", ""),
        geography=inputs.get("geography", "India"),
        target_segment=inputs.get("target_segment", ""),
        keywords=", ".join(inputs.get("keywords", [])),
        rag_context=inputs.get("rag_context", "No knowledge base context available."),
        conversation_context=inputs.get("conversation_context", "No prior conversation."),
    )
