"""
RETENX Business Decision & Constrained Retention Optimization Engine.

Uses SciPy MILP (Mixed-Integer Linear Programming) to allocate a fixed
retention budget across high-risk customers to maximize expected net
incremental contribution, subject to budget and targeting constraints.

DISCLAIMER: Intervention effectiveness (retention success rate) is an explicit
user-configurable assumption; churn probability alone does not establish causal
intervention lift without controlled experimentation (A/B testing).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp


@dataclass
class SimulationParams:
    budget: float = 15000.0
    targeting_threshold: float = 0.40
    cost_per_customer: float = 25.0
    assumed_success_rate: float = 0.35
    discount_pct: float = 15.0
    clv_horizon_months: int = 12
    strategy_name: str = "Balanced"


def optimize_retention_allocation(
    customers: List[Dict[str, Any]],
    params: SimulationParams,
) -> Dict[str, Any]:
    """
    Solve 0-1 Knapsack / MILP for optimal customer retention targeting.

    customers: list of dicts with keys:
      customer_id, churn_probability, mrr, value_tier, risk_tier
    """
    eligible = [
        c for c in customers
        if float(c["churn_probability"]) >= params.targeting_threshold
    ]

    if not eligible or params.budget < params.cost_per_customer:
        return {
            "strategy_name": params.strategy_name,
            "eligible_customers": len(eligible),
            "customers_targeted": 0,
            "campaign_expenditure": 0.0,
            "expected_revenue_loss_unmitigated": round(
                sum(float(c["churn_probability"]) * float(c["mrr"]) * params.clv_horizon_months for c in eligible),
                2,
            ),
            "expected_revenue_recovered": 0.0,
            "discount_cost": 0.0,
            "net_incremental_contribution": 0.0,
            "roi_pct": 0.0,
            "break_even_retention_rate": 1.0,
            "targeted_customer_ids": [],
            "assumption_note": (
                f"Assumes {params.assumed_success_rate*100:.0f}% intervention success rate "
                f"over a {params.clv_horizon_months}-month horizon (non-causal simulation)."
            ),
        }

    probs = np.array([float(c["churn_probability"]) for c in eligible], dtype=float)
    mrrs = np.array([float(c["mrr"]) for c in eligible], dtype=float)
    horizon_values = mrrs * params.clv_horizon_months

    # Expected gross revenue saved if targeted = p_i * assumed_success_rate * horizon_value_i
    gross_saved = probs * params.assumed_success_rate * horizon_values
    # Cost of discount if retained = p_i * assumed_success_rate * (discount_pct/100) * horizon_value_i
    discount_costs = probs * params.assumed_success_rate * (params.discount_pct / 100.0) * horizon_values
    # Net value per customer = gross_saved - discount_costs - cost_per_customer
    net_benefit = gross_saved - discount_costs - params.cost_per_customer

    # Only consider positive-net-benefit customers for MILP
    n = len(eligible)
    # Maximize net_benefit @ x  <=> Minimize (-net_benefit) @ x
    c_obj = -net_benefit
    integrality = np.ones(n)
    bounds = Bounds(lb=0, ub=1)
    # Budget constraint: sum(cost_per_customer * x_i) <= budget
    A = np.full((1, n), params.cost_per_customer, dtype=float)
    constraints = LinearConstraint(A, lb=-np.inf, ub=params.budget)

    res = milp(c=c_obj, integrality=integrality, bounds=bounds, constraints=constraints)

    if res.success and res.x is not None:
        selected_mask = (res.x > 0.5) & (net_benefit > 0)
    else:
        # Deterministic greedy fallback by net benefit ratio
        order = np.argsort(-net_benefit)
        selected_mask = np.zeros(n, dtype=bool)
        spent = 0.0
        for idx in order:
            if net_benefit[idx] <= 0:
                break
            if spent + params.cost_per_customer <= params.budget:
                selected_mask[idx] = True
                spent += params.cost_per_customer

    targeted_count = int(selected_mask.sum())
    campaign_spend = round(targeted_count * params.cost_per_customer, 2)
    rev_recovered = round(float(gross_saved[selected_mask].sum()), 2)
    disc_cost = round(float(discount_costs[selected_mask].sum()), 2)
    net_contrib = round(rev_recovered - disc_cost - campaign_spend, 2)
    total_cost = campaign_spend + disc_cost
    roi_pct = round((net_contrib / total_cost) * 100.0, 2) if total_cost > 0 else 0.0

    unmitigated_loss = round(float((probs * horizon_values).sum()), 2)
    targeted_gross_at_risk = float((probs[selected_mask] * horizon_values[selected_mask]).sum())
    break_even_rate = (
        round(campaign_spend / max(targeted_gross_at_risk * (1.0 - params.discount_pct / 100.0), 1e-6), 4)
        if targeted_count > 0 else 1.0
    )

    targeted_ids = [eligible[i]["customer_id"] for i in range(n) if selected_mask[i]]

    return {
        "strategy_name": params.strategy_name,
        "eligible_customers": len(eligible),
        "customers_targeted": targeted_count,
        "campaign_expenditure": campaign_spend,
        "discount_cost": disc_cost,
        "expected_revenue_loss_unmitigated": unmitigated_loss,
        "expected_revenue_recovered": rev_recovered,
        "net_incremental_contribution": net_contrib,
        "roi_pct": roi_pct,
        "break_even_retention_rate": min(break_even_rate, 1.0),
        "targeted_customer_ids": targeted_ids[:50],  # top 50 IDs for preview
        "assumption_note": (
            f"Assumes {params.assumed_success_rate*100:.0f}% intervention success rate "
            f"over a {params.clv_horizon_months}-month horizon (non-causal simulation)."
        ),
    }


def compare_three_strategies(
    customers: List[Dict[str, Any]],
    base_budget: float = 15000.0,
    clv_horizon_months: int = 12,
) -> Dict[str, Any]:
    """Compare Conservative, Balanced, and Aggressive retention strategies plus sensitivity analysis."""
    strategies = [
        SimulationParams(
            budget=round(base_budget * 0.65, 2),
            targeting_threshold=0.60,
            cost_per_customer=20.0,
            assumed_success_rate=0.30,
            discount_pct=10.0,
            clv_horizon_months=clv_horizon_months,
            strategy_name="Conservative",
        ),
        SimulationParams(
            budget=base_budget,
            targeting_threshold=0.40,
            cost_per_customer=25.0,
            assumed_success_rate=0.35,
            discount_pct=15.0,
            clv_horizon_months=clv_horizon_months,
            strategy_name="Balanced",
        ),
        SimulationParams(
            budget=round(base_budget * 1.40, 2),
            targeting_threshold=0.25,
            cost_per_customer=30.0,
            assumed_success_rate=0.42,
            discount_pct=20.0,
            clv_horizon_months=clv_horizon_months,
            strategy_name="Aggressive",
        ),
    ]

    comparisons = [optimize_retention_allocation(customers, s) for s in strategies]

    # Sensitivity analysis on Balanced strategy across success rates
    sensitivity = []
    for rate in [0.15, 0.25, 0.35, 0.45, 0.55]:
        p = SimulationParams(
            budget=base_budget,
            targeting_threshold=0.40,
            cost_per_customer=25.0,
            assumed_success_rate=rate,
            discount_pct=15.0,
            clv_horizon_months=clv_horizon_months,
            strategy_name=f"Rate {int(rate*100)}%",
        )
        res = optimize_retention_allocation(customers, p)
        sensitivity.append({
            "assumed_success_rate_pct": int(rate * 100),
            "customers_targeted": res["customers_targeted"],
            "expected_revenue_recovered": res["expected_revenue_recovered"],
            "net_incremental_contribution": res["net_incremental_contribution"],
            "roi_pct": res["roi_pct"],
        })

    return {
        "strategies": comparisons,
        "sensitivity_analysis": sensitivity,
    }
