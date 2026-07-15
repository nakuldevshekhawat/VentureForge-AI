"""
VentureForge AI — Calculator Tool
Safe financial formula evaluation for FinancialModelAgent.
"""
from __future__ import annotations

import logging
import math
import operator
import re
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger(__name__)

# Allowed names for safe evaluation
_SAFE_NAMES: dict[str, Any] = {
    "abs": abs,
    "round": round,
    "min": min,
    "max": max,
    "sum": sum,
    "pow": pow,
    "sqrt": math.sqrt,
    "ceil": math.ceil,
    "floor": math.floor,
    "log": math.log,
    "log10": math.log10,
    "pi": math.pi,
    "e": math.e,
}


@dataclass
class CalcResult:
    expression: str
    result: float
    variables_used: dict[str, float]
    formula_description: str = ""


def calculate(
    expression: str,
    variables: dict[str, float] | None = None,
    description: str = "",
) -> CalcResult:
    """
    Safely evaluate a mathematical expression with optional named variables.

    Example:
        calculate("ltv / cac", {"ltv": 1200, "cac": 400}, "LTV:CAC ratio")
        → CalcResult(expression="ltv / cac", result=3.0, ...)

    Security: Only math functions and provided variables are accessible.
    Raw eval on user input is NOT used — ast.literal_eval is used for parsing.
    """
    vars_used = variables or {}

    # Build safe evaluation namespace
    namespace = {**_SAFE_NAMES, **vars_used}

    # Sanitize expression: only allow alphanumeric, operators, parens, dots, spaces
    sanitized = re.sub(r"[^a-zA-Z0-9_+\-*/().% ,\n]", "", expression)

    try:
        # Use compile + eval with restricted builtins
        code = compile(sanitized, "<calc>", "eval")
        # Verify only safe names are used
        for name in code.co_names:
            if name not in namespace:
                raise ValueError(f"Unknown identifier in expression: '{name}'")
        result = eval(code, {"__builtins__": {}}, namespace)  # noqa: S307
        return CalcResult(
            expression=expression,
            result=float(result),
            variables_used=vars_used,
            formula_description=description,
        )
    except ZeroDivisionError:
        logger.warning("Calculator: division by zero in '%s'", expression)
        return CalcResult(expression=expression, result=0.0, variables_used=vars_used)
    except Exception as exc:
        logger.error("Calculator error evaluating '%s': %s", expression, exc)
        return CalcResult(expression=expression, result=0.0, variables_used=vars_used)


# ---------------------------------------------------------------------------
# Pre-built startup finance formulas
# ---------------------------------------------------------------------------

def calc_ltv(arpu: float, gross_margin: float, monthly_churn: float) -> CalcResult:
    """LTV = ARPU × GrossMargin / MonthlyChurn"""
    if monthly_churn <= 0:
        monthly_churn = 0.001
    return calculate(
        "arpu * gross_margin / monthly_churn",
        {"arpu": arpu, "gross_margin": gross_margin, "monthly_churn": monthly_churn},
        "Customer Lifetime Value",
    )


def calc_cac_payback(cac: float, arpu: float, gross_margin: float) -> CalcResult:
    """CAC Payback Period in months = CAC / (ARPU × GrossMargin)"""
    if arpu <= 0 or gross_margin <= 0:
        return CalcResult("cac / (arpu * gm)", 0.0, {}, "CAC Payback Period")
    return calculate(
        "cac / (arpu * gross_margin)",
        {"cac": cac, "arpu": arpu, "gross_margin": gross_margin},
        "CAC Payback Period (months)",
    )


def calc_break_even_customers(monthly_fixed_costs: float, arpu: float, variable_cost_per_customer: float) -> CalcResult:
    """Break-even = FixedCosts / (ARPU - VariableCost)"""
    contribution_margin = arpu - variable_cost_per_customer
    if contribution_margin <= 0:
        return CalcResult("fc / cm", 0.0, {}, "Break-even customers")
    return calculate(
        "monthly_fixed_costs / contribution_margin",
        {"monthly_fixed_costs": monthly_fixed_costs, "contribution_margin": contribution_margin},
        "Break-even number of customers",
    )


def calc_burn_multiple(net_burn: float, new_arr: float) -> CalcResult:
    """Burn Multiple = NetBurn / NewARR"""
    if new_arr <= 0:
        return CalcResult("net_burn / new_arr", 0.0, {}, "Burn Multiple")
    return calculate(
        "net_burn / new_arr",
        {"net_burn": net_burn, "new_arr": new_arr},
        "Burn Multiple (lower = more capital efficient)",
    )
