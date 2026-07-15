"""
VentureForge AI — Chart Tool
Generates Chart.js-compatible JSON for frontend data visualisation.
No LLM calls — purely deterministic data transformation.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class ChartData:
    chart_type: str     # "bar" | "line" | "pie" | "doughnut" | "radar"
    title: str
    data: dict[str, Any]    # Chart.js data object

    def to_dict(self) -> dict:
        return {
            "type": self.chart_type,
            "options": {"plugins": {"title": {"display": True, "text": self.title}}},
            "data": self.data,
        }


def market_size_chart(
    tam: str,
    sam: str,
    som: str,
    title: str = "Market Opportunity (TAM / SAM / SOM)",
) -> ChartData:
    """Generate a funnel/bar chart for TAM/SAM/SOM."""
    labels = ["TAM (Total Addressable Market)", "SAM (Serviceable Addressable Market)", "SOM (Obtainable Market)"]
    values = [_parse_value(tam), _parse_value(sam), _parse_value(som)]

    return ChartData(
        chart_type="bar",
        title=title,
        data={
            "labels": labels,
            "datasets": [{
                "label": "Market Size ($B)",
                "data": values,
                "backgroundColor": ["#3b82d4", "#7c5cd8", "#10b981"],
            }],
        },
    )


def revenue_projection_chart(projections: list[dict], title: str = "3-Year Revenue Projection") -> ChartData:
    """Generate a multi-series line chart from FinancialModelAgent projections."""
    labels = [f"Year {p.get('year', i + 1)}" for i, p in enumerate(projections)]
    revenues = [_parse_value(p.get("annual_revenue", "0")) for p in projections]
    costs = [_parse_value(p.get("annual_costs", "0")) for p in projections]
    gross_profits = [_parse_value(p.get("gross_profit", "0")) for p in projections]

    return ChartData(
        chart_type="line",
        title=title,
        data={
            "labels": labels,
            "datasets": [
                {"label": "Revenue", "data": revenues, "borderColor": "#10b981", "fill": False},
                {"label": "Costs", "data": costs, "borderColor": "#ef4444", "fill": False},
                {"label": "Gross Profit", "data": gross_profits, "borderColor": "#3b82d4", "fill": False},
            ],
        },
    )


def competitor_radar_chart(competitors: list[dict], axes: list[str] | None = None) -> ChartData:
    """Generate a radar chart comparing competitors on key dimensions."""
    if axes is None:
        axes = ["Product", "Price", "Support", "Integration", "Brand", "Speed"]

    datasets = []
    colors = ["#3b82d4", "#7c5cd8", "#10b981", "#f59e0b", "#ef4444"]

    for i, comp in enumerate(competitors[:5]):
        color = colors[i % len(colors)]
        datasets.append({
            "label": comp.get("name", f"Competitor {i + 1}"),
            "data": [3] * len(axes),  # Placeholder — would need actual scoring
            "borderColor": color,
            "backgroundColor": f"{color}33",
        })

    return ChartData(
        chart_type="radar",
        title="Competitor Comparison",
        data={"labels": axes, "datasets": datasets},
    )


def _parse_value(value_str: str | int | float) -> float:
    """Parse a value string like '$2.5B', '₹500M', '1.2M' into a float."""
    if isinstance(value_str, (int, float)):
        return float(value_str)

    s = str(value_str).replace(",", "").strip()
    # Remove currency symbols
    s = s.replace("$", "").replace("₹", "").replace("€", "").replace("£", "").strip()

    multipliers = {"T": 1e12, "B": 1e9, "M": 1e6, "K": 1e3, "k": 1e3}
    for suffix, mult in multipliers.items():
        if s.endswith(suffix):
            try:
                return float(s[:-1]) * mult
            except ValueError:
                pass

    try:
        return float(s.split()[0])
    except (ValueError, IndexError):
        return 0.0
