"""
VentureForge AI — Business Model Prompts
System and user prompts for BusinessModelAgent.
"""
from __future__ import annotations

SYSTEM_PROMPT = """\
You are an expert startup strategist and business model designer with deep expertise
in the Business Model Canvas framework and revenue strategy. You help founders design
sustainable, scalable business models based on their idea and market context.
You always respond in valid JSON format."""

USER_PROMPT_TEMPLATE = """\
<|system|>
{system_prompt}
<|user|>
Design a comprehensive business model for the following startup.

STARTUP IDEA:
{idea_summary}

MARKET INTELLIGENCE:
{market_intel_summary}

Startup Stage: {stage}

KNOWLEDGE BASE CONTEXT:
{rag_context}

Design the business model in the following JSON format exactly:
{{
  "bmc": {{
    "key_partners": ["<partner type 1>", "<partner type 2>"],
    "key_activities": ["<activity 1>", "<activity 2>", "<activity 3>"],
    "key_resources": ["<resource 1>", "<resource 2>"],
    "value_propositions": ["<value prop 1>", "<value prop 2>"],
    "customer_relationships": ["<relationship type 1>", "<relationship type 2>"],
    "channels": ["<channel 1>", "<channel 2>"],
    "customer_segments": ["<segment 1>", "<segment 2>"],
    "cost_structure": {{
      "main_costs": ["<cost 1>", "<cost 2>", "<cost 3>"],
      "cost_drivers": "<brief explanation of main cost drivers>",
      "cost_model": "<fixed-heavy|variable-heavy|mixed>"
    }},
    "revenue_streams": ["<stream 1>", "<stream 2>"]
  }},
  "recommended_revenue_model": "<SaaS Subscription|Usage-Based|Marketplace|Freemium|Transactional|Hybrid>",
  "revenue_model_rationale": "<Why this model fits this startup>",
  "pricing_tiers": [
    {{
      "tier_name": "<e.g., Starter>",
      "price": "<e.g., $49/month>",
      "target_customer": "<who this tier is for>",
      "features": ["<feature 1>", "<feature 2>", "<feature 3>"]
    }}
  ],
  "go_to_market_strategy": {{
    "phase_1": "<first 3 months approach>",
    "phase_2": "<months 4-12 approach>",
    "primary_channel": "<most important customer acquisition channel>",
    "initial_target_customer": "<most specific first customer profile>"
  }},
  "key_metrics_to_track": ["<metric 1>", "<metric 2>", "<metric 3>"]
}}
<|assistant|>
"""


def build_prompt(inputs: dict) -> str:
    market_intel = inputs.get("market_intel_output", {})
    market_summary = ""
    if market_intel:
        content = market_intel.get("content", market_intel)
        market_summary = (
            f"TAM: {content.get('tam_estimate', {}).get('value', 'Unknown')}\n"
            f"SAM: {content.get('sam_estimate', {}).get('value', 'Unknown')}\n"
            f"Key trends: {', '.join(content.get('market_trends', [])[:3])}"
        )

    return USER_PROMPT_TEMPLATE.format(
        system_prompt=SYSTEM_PROMPT,
        idea_summary=inputs.get("idea_summary", ""),
        market_intel_summary=market_summary or "Market research not yet available.",
        stage=inputs.get("stage", "idea"),
        rag_context=inputs.get("rag_context", "No knowledge base context available."),
    )
