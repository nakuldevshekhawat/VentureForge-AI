"""
Unit tests for standalone tools — calculator, chart, document formatter.
"""
from __future__ import annotations

import pytest

from backend.tools.calculator_tool import (
    CalcResult,
    calc_break_even_customers,
    calc_burn_multiple,
    calc_cac_payback,
    calc_ltv,
    calculate,
)
from backend.tools.chart_tool import _parse_value, market_size_chart, revenue_projection_chart
from backend.tools.document_formatter import _build_xai_summary, format_blueprint


# ---------------------------------------------------------------------------
# Calculator tests
# ---------------------------------------------------------------------------


def test_calculate_basic_expression():
    result = calculate("2 + 3 * 4")
    assert result.result == pytest.approx(14.0)


def test_calculate_with_variables():
    result = calculate("ltv / cac", {"ltv": 1200.0, "cac": 400.0}, "LTV:CAC ratio")
    assert result.result == pytest.approx(3.0)
    assert result.formula_description == "LTV:CAC ratio"


def test_calc_ltv():
    result = calc_ltv(arpu=200.0, gross_margin=0.72, monthly_churn=0.03)
    # LTV = 200 * 0.72 / 0.03 = 4800
    assert result.result == pytest.approx(4800.0)


def test_calc_cac_payback():
    result = calc_cac_payback(cac=1200.0, arpu=200.0, gross_margin=0.72)
    # 1200 / (200 * 0.72) = 1200 / 144 ≈ 8.33 months
    assert result.result == pytest.approx(1200 / 144)


def test_calc_break_even_customers():
    result = calc_break_even_customers(
        monthly_fixed_costs=50000.0,
        arpu=300.0,
        variable_cost_per_customer=30.0,
    )
    # 50000 / (300 - 30) = 50000 / 270 ≈ 185.2
    assert result.result == pytest.approx(50000 / 270)


def test_calc_burn_multiple():
    result = calc_burn_multiple(net_burn=100000.0, new_arr=200000.0)
    assert result.result == pytest.approx(0.5)


def test_calculate_division_by_zero():
    result = calculate("x / y", {"x": 10.0, "y": 0.0})
    assert result.result == 0.0  # Should not raise


def test_calculate_blocks_unknown_identifier():
    """Security: unknown names should cause a ValueError, not arbitrary code exec."""
    result = calculate("unknown_function(1)")
    assert result.result == 0.0


# ---------------------------------------------------------------------------
# Chart tool tests
# ---------------------------------------------------------------------------


def test_parse_value_dollar_billions():
    assert _parse_value("$2.5B") == pytest.approx(2.5e9)


def test_parse_value_rupees_millions():
    assert _parse_value("₹500M") == pytest.approx(500e6)


def test_parse_value_plain_number():
    assert _parse_value("1234.56") == pytest.approx(1234.56)


def test_market_size_chart_structure():
    chart = market_size_chart(tam="$6B", sam="$1.2B", som="$12M")
    assert chart.chart_type == "bar"
    data = chart.data
    assert len(data["labels"]) == 3
    assert data["datasets"][0]["data"][0] == pytest.approx(6e9)


def test_revenue_projection_chart():
    projections = [
        {"year": 1, "annual_revenue": "$120K", "annual_costs": "$280K", "gross_profit": "$80K"},
        {"year": 2, "annual_revenue": "$600K", "annual_costs": "$500K", "gross_profit": "$420K"},
        {"year": 3, "annual_revenue": "$2M", "annual_costs": "$1.2M", "gross_profit": "$1.4M"},
    ]
    chart = revenue_projection_chart(projections)
    assert chart.chart_type == "line"
    assert len(chart.data["datasets"]) == 3


# ---------------------------------------------------------------------------
# Document formatter tests
# ---------------------------------------------------------------------------


def test_format_blueprint_assembles_sections():
    from tests.fixtures.sample_idea import SAMPLE_AGENT_OUTPUT, SAMPLE_PROJECT_ID, SAMPLE_IDEA

    doc = format_blueprint(
        project_id=SAMPLE_PROJECT_ID,
        idea_summary=SAMPLE_IDEA,
        agent_outputs={"market_intel": SAMPLE_AGENT_OUTPUT},
        version=1,
    )
    assert doc.project_id == SAMPLE_PROJECT_ID
    assert "market_intel" in doc.sections
    assert doc.total_tokens_used == 1400


def test_blueprint_to_markdown():
    from tests.fixtures.sample_idea import SAMPLE_AGENT_OUTPUT, SAMPLE_PROJECT_ID, SAMPLE_IDEA

    doc = format_blueprint(
        project_id=SAMPLE_PROJECT_ID,
        idea_summary=SAMPLE_IDEA,
        agent_outputs={"market_intel": SAMPLE_AGENT_OUTPUT},
        version=1,
    )
    md = doc.to_markdown()
    assert "VentureForge AI" in md
    assert "Market Intelligence" in md
    assert "IBM Granite" in md


def test_xai_summary_deduplicates_sources():
    agent_outputs = {
        "market_intel": {
            "xai_metadata": {
                "agent": "MarketIntelAgent",
                "sources": [
                    {"chunk_id": "c1", "document": "Doc A", "corpus_type": "market_reports", "relevance_score": 0.9, "excerpt": "..."},
                    {"chunk_id": "c1", "document": "Doc A", "corpus_type": "market_reports", "relevance_score": 0.9, "excerpt": "..."},  # duplicate
                ],
                "confidence_level": "high",
            }
        }
    }
    summary = _build_xai_summary(agent_outputs)
    assert summary["total_sources_cited"] == 1  # deduplicated
