"""
VentureForge AI — Test Fixtures
Shared test data used across all unit and integration tests.
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# Sample startup idea — used consistently across all tests
# ---------------------------------------------------------------------------

SAMPLE_IDEA = (
    "EduSpark is an AI-powered personalized tutoring platform for rural India. "
    "We use vernacular language AI tutors (powered by IBM Granite) to deliver "
    "K-12 curriculum content to students in tier-2 and tier-3 cities who lack "
    "access to quality teachers. Students learn through conversation and adaptive "
    "exercises. We charge ₹299/month per student and target 5 million rural students."
)

SAMPLE_PROJECT_ID = "project_" + "a" * 32
SAMPLE_USER_ID = "user_" + "b" * 32
SAMPLE_SESSION_ID = "12345678-1234-1234-1234-123456789abc"

SAMPLE_INTENT = {
    "idea_summary": "AI tutoring platform for rural India students using vernacular language models",
    "industry": "edtech",
    "industry_tags": ["edtech", "ai_ml", "india", "b2c"],
    "stage": "idea",
    "geography": "India",
    "target_segment": "K-12 students in tier-2/3 cities",
    "business_model_hypothesis": "B2C",
    "unique_value_proposition": "Vernacular AI tutor at 1/10th the cost of private tutors",
    "key_challenges": ["internet connectivity in rural areas", "parent adoption"],
    "keywords": ["edtech", "ai", "vernacular", "k12", "india", "tutoring"],
}

SAMPLE_MARKET_INTEL_CONTENT = {
    "tam_estimate": {"value": "$6B", "methodology": "India EdTech total market", "year": "2024"},
    "sam_estimate": {"value": "$1.2B", "methodology": "Vernacular K-12 segment, tier-2/3 cities"},
    "som_estimate": {"value": "$12M", "methodology": "2% of SAM in Year 3"},
    "market_growth_rate": "22% CAGR through 2030",
    "competitor_matrix": [
        {
            "name": "BYJU's",
            "description": "Large Indian EdTech platform",
            "strengths": ["Brand recognition", "Content library"],
            "weaknesses": ["Expensive", "Limited vernacular"],
            "market_position": "leader",
        }
    ],
    "market_trends": [
        "Vernacular content adoption growing 3x faster than English",
        "Government push for NEP 2020 digital learning",
        "Smartphone penetration in rural India at 45% and rising",
    ],
    "customer_persona": {
        "name": "Rural Rahul",
        "role": "Class 9 student",
        "demographics": "14 years, Tier-3 city Uttar Pradesh",
        "goals": ["Pass board exams", "Learn English"],
        "pain_points": ["No quality tutor nearby", "Can't afford coaching"],
        "jobs_to_be_done": "Get exam-ready without leaving village",
        "willingness_to_pay": "₹200-400/month",
    },
}

SAMPLE_AGENT_OUTPUT = {
    "agent_name": "MarketIntelAgent",
    "section": "market_intel",
    "content": SAMPLE_MARKET_INTEL_CONTENT,
    "xai_metadata": {
        "agent": "MarketIntelAgent",
        "model": "ibm/granite-13b-chat-v2",
        "reasoning_steps": ["Retrieved market reports", "Applied TAM/SAM/SOM framework"],
        "sources": [
            {
                "chunk_id": "test_chunk_001",
                "document": "India EdTech Market 2024",
                "corpus_type": "market_reports",
                "relevance_score": 0.87,
                "excerpt": "India EdTech market valued at $6B...",
            }
        ],
        "assumptions": ["Market data from 2024 reports"],
        "confidence_level": "medium",
        "disclaimer": "AI-generated content.",
    },
    "token_usage": {"prompt_tokens": 800, "completion_tokens": 600, "total_tokens": 1400},
}

# LLM mock responses
MOCK_INTENT_JSON = '{"idea_summary": "AI tutoring for rural India", "industry": "edtech", "geography": "India", "stage": "idea", "keywords": ["edtech", "ai"]}'
MOCK_MARKET_JSON = '{"tam_estimate": {"value": "$6B", "methodology": "test"}, "sam_estimate": {"value": "$1B", "methodology": "test"}, "som_estimate": {"value": "$12M", "methodology": "test"}, "market_growth_rate": "22%", "competitor_matrix": [], "market_trends": ["trend1"], "customer_persona": {"name": "Test User", "role": "student", "demographics": "India", "goals": ["learn"], "pain_points": ["cost"], "jobs_to_be_done": "learn", "willingness_to_pay": "300/month"}}'
MOCK_BMC_JSON = '{"bmc": {"key_partners": ["telecom"], "key_activities": ["content"], "key_resources": ["AI"], "value_propositions": ["affordable tutoring"], "customer_relationships": ["self-serve"], "channels": ["mobile app"], "customer_segments": ["rural students"], "cost_structure": {"main_costs": ["cloud"], "cost_drivers": "cloud", "cost_model": "mixed"}, "revenue_streams": ["subscription"]}, "recommended_revenue_model": "SaaS Subscription", "revenue_model_rationale": "test", "pricing_tiers": [{"tier_name": "Basic", "price": "₹299/month", "target_customer": "student", "features": ["AI tutor"]}], "go_to_market_strategy": {"phase_1": "test", "phase_2": "test", "primary_channel": "mobile", "initial_target_customer": "students"}}'
