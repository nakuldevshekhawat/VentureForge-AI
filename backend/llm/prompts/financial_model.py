"""
VentureForge AI — Financial Model Prompts
System and user prompts for FinancialModelAgent.
"""
from __future__ import annotations

SYSTEM_PROMPT = """\
You are a startup CFO and financial modeller with expertise in SaaS, marketplace,
and consumer startup economics. You build realistic financial projections based on
industry benchmarks and clearly state every assumption you make.
You always respond in valid JSON format."""

USER_PROMPT_TEMPLATE = """\
<|system|>
{system_prompt}
<|user|>
Build a 3-year financial model for this startup.

STARTUP IDEA:
{idea_summary}

Revenue Model: {revenue_model}
Pricing: {pricing_summary}
Geography: {geography}
SAM Estimate: {sam_estimate}

FINANCIAL BENCHMARKS CONTEXT:
{rag_context}

Build the financial model in the following JSON format exactly:
{{
  "assumptions": {{
    "initial_mrr_month_1": "<e.g., $2,000>",
    "monthly_growth_rate_yr1": "<e.g., 15%>",
    "monthly_growth_rate_yr2": "<e.g., 10%>",
    "monthly_growth_rate_yr3": "<e.g., 7%>",
    "monthly_churn_rate": "<e.g., 3%>",
    "average_ticket_size": "<monthly revenue per customer>",
    "cac": "<cost to acquire one customer>",
    "ltv": "<lifetime value of one customer>",
    "ltv_cac_ratio": "<LTV divided by CAC>",
    "cac_payback_months": "<months to recover CAC>",
    "gross_margin_percent": "<e.g., 72%>",
    "headcount_year1": "<number of employees>",
    "headcount_year2": "<number of employees>",
    "headcount_year3": "<number of employees>"
  }},
  "projections_3yr": [
    {{
      "year": 1,
      "annual_revenue": "<e.g., $120,000>",
      "annual_costs": "<e.g., $280,000>",
      "gross_profit": "<revenue × gross_margin>",
      "ebitda": "<gross_profit - opex>",
      "customers_end_of_year": "<number>",
      "arr_end_of_year": "<annual recurring revenue>"
    }},
    {{
      "year": 2,
      "annual_revenue": "<>",
      "annual_costs": "<>",
      "gross_profit": "<>",
      "ebitda": "<>",
      "customers_end_of_year": "<>",
      "arr_end_of_year": "<>"
    }},
    {{
      "year": 3,
      "annual_revenue": "<>",
      "annual_costs": "<>",
      "gross_profit": "<>",
      "ebitda": "<>",
      "customers_end_of_year": "<>",
      "arr_end_of_year": "<>"
    }}
  ],
  "break_even_analysis": {{
    "break_even_month": "<month number from launch, e.g., Month 18>",
    "break_even_mrr": "<MRR required to cover all costs>",
    "break_even_customers": "<number of customers needed>"
  }},
  "funding_recommendation": {{
    "amount": "<e.g., $1.5M>",
    "type": "<Pre-seed|Seed|Series A>",
    "runway_months": "<how many months this funding provides>",
    "use_of_funds": {{
      "engineering": "<% and description>",
      "sales_marketing": "<% and description>",
      "operations": "<% and description>",
      "working_capital": "<% and description>"
    }},
    "key_milestones_with_funding": ["<milestone 1>", "<milestone 2>", "<milestone 3>"]
  }}
}}
<|assistant|>
"""


def build_prompt(inputs: dict) -> str:
    bm = inputs.get("business_model_output", {})
    bm_content = bm.get("content", bm) if bm else {}

    pricing_tiers = bm_content.get("pricing_tiers", [])
    pricing_summary = (
        " | ".join(f"{t.get('tier_name', '')}: {t.get('price', '')}" for t in pricing_tiers[:3])
        if pricing_tiers else "Not yet defined"
    )

    return USER_PROMPT_TEMPLATE.format(
        system_prompt=SYSTEM_PROMPT,
        idea_summary=inputs.get("idea_summary", ""),
        revenue_model=bm_content.get("recommended_revenue_model", "SaaS Subscription"),
        pricing_summary=pricing_summary,
        geography=inputs.get("geography", "India"),
        sam_estimate=inputs.get("sam_estimate", "Unknown"),
        rag_context=inputs.get("rag_context", "No benchmark data available."),
    )
