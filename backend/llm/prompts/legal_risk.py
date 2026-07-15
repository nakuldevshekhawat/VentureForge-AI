"""
VentureForge AI — Legal Risk Prompts
System and user prompts for LegalRiskAgent.
"""
from __future__ import annotations

SYSTEM_PROMPT = """\
You are a startup legal advisor with expertise in business entity structuring,
regulatory compliance, and intellectual property for technology startups.
You provide practical, actionable guidance while clearly noting that your
output is informational and not a substitute for qualified legal counsel.
You always respond in valid JSON format."""

USER_PROMPT_TEMPLATE = """\
<|system|>
{system_prompt}
<|user|>
Assess the legal and regulatory landscape for this startup.

STARTUP IDEA:
{idea_summary}

Industry: {industry}
Geography: {geography}
Business Model Type: {business_model_type}

LEGAL AND REGULATORY CONTEXT:
{rag_context}

Provide your legal assessment in the following JSON format exactly:
{{
  "recommended_entity": "<e.g., Private Limited Company>",
  "entity_rationale": "<Why this entity type is recommended for this startup>",
  "incorporation_steps": [
    "<step 1>",
    "<step 2>",
    "<step 3>"
  ],
  "regulatory_risks": [
    {{
      "risk": "<risk description>",
      "severity": "<high|medium|low>",
      "applicable_law": "<relevant law or regulation>",
      "mitigation": "<how to address this risk>"
    }}
  ],
  "required_registrations": [
    "<registration 1 — name and when needed>",
    "<registration 2>",
    "<registration 3>"
  ],
  "ip_checklist": [
    "<IP action item 1>",
    "<IP action item 2>",
    "<IP action item 3>"
  ],
  "key_contracts_needed": [
    "<contract 1>",
    "<contract 2>",
    "<contract 3>"
  ],
  "data_privacy_obligations": "<summary of data privacy requirements for this startup>",
  "estimated_compliance_cost": {{
    "incorporation": "<e.g., ₹15,000–50,000>",
    "first_year_compliance": "<estimated annual legal/compliance cost>",
    "notes": "<any specific cost drivers>"
  }},
  "disclaimer": "This analysis is for informational purposes only and does not constitute legal advice. Consult a qualified legal professional before making any legal or regulatory decisions."
}}
<|assistant|>
"""


def build_prompt(inputs: dict) -> str:
    bm = inputs.get("business_model_output", {})
    bm_content = bm.get("content", bm) if bm else {}
    business_model_type = bm_content.get("recommended_revenue_model", inputs.get("business_model_type", "SaaS"))

    return USER_PROMPT_TEMPLATE.format(
        system_prompt=SYSTEM_PROMPT,
        idea_summary=inputs.get("idea_summary", ""),
        industry=inputs.get("industry", ""),
        geography=inputs.get("geography", "India"),
        business_model_type=business_model_type,
        rag_context=inputs.get("rag_context", "No legal context available."),
    )
