"""
VentureForge AI — Orchestrator Prompts
Intent parsing prompt for the OrchestratorAgent.
"""
from __future__ import annotations

INTENT_PARSE_SYSTEM = """\
You are an expert startup advisor intake analyst.
Your job is to parse a founder's startup idea description and extract structured
information. Be specific — infer reasonable defaults when not explicitly stated.
Always respond in valid JSON format."""

INTENT_PARSE_TEMPLATE = """\
<|system|>
{system_prompt}
<|user|>
Parse this startup idea into a structured intent object:

"{idea_text}"

Extract and infer the following JSON:
{{
  "idea_summary": "<1-2 sentence clear description of what the startup does>",
  "industry": "<primary industry: saas|fintech|edtech|healthtech|ecommerce|ai_ml|logistics|agtech|other>",
  "industry_tags": ["<tag1>", "<tag2>"],
  "stage": "<idea|mvp|growth|scale>",
  "geography": "<primary geography: India|USA|Global|Southeast Asia|Europe|other>",
  "target_segment": "<primary target customer segment>",
  "business_model_hypothesis": "<B2B SaaS|B2C|Marketplace|D2C|Enterprise|Freemium|other>",
  "unique_value_proposition": "<what makes this idea different in 1 sentence>",
  "key_challenges": ["<anticipated challenge 1>", "<anticipated challenge 2>"],
  "keywords": ["<relevant keyword 1>", "<keyword 2>", "<keyword 3>"]
}}
<|assistant|>
"""


def build_intent_prompt(idea_text: str) -> str:
    return INTENT_PARSE_TEMPLATE.format(
        system_prompt=INTENT_PARSE_SYSTEM,
        idea_text=idea_text,
    )
