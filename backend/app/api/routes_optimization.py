"""Retention Strategy Simulation & Constrained Optimization Endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.tables import (
    AuditLog,
    BusinessScenario,
    ChurnPrediction,
    Customer,
    Subscription,
    User,
)
from backend.app.schemas.schemas import SimulationRequest
from optimization.engine import (
    SimulationParams,
    compare_three_strategies,
    optimize_retention_allocation,
)

router = APIRouter(prefix="/api/optimization", tags=["Optimization & Strategy"])


def _load_opt_customers(db: Session):
    rows = (
        db.query(Customer.customer_id, Customer.value_tier, Subscription.monthly_recurring_revenue, ChurnPrediction.churn_probability, ChurnPrediction.risk_tier)
        .join(Subscription, Customer.customer_id == Subscription.customer_id)
        .join(ChurnPrediction, Customer.customer_id == ChurnPrediction.customer_id)
        .all()
    )
    return [
        {
            "customer_id": r[0],
            "value_tier": r[1],
            "mrr": float(r[2]),
            "churn_probability": float(r[3]),
            "risk_tier": r[4],
        }
        for r in rows
    ]


@router.post("/simulate")
def run_simulation(
    req: SimulationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    customers = _load_opt_customers(db)
    params = SimulationParams(
        budget=req.budget,
        targeting_threshold=req.targeting_threshold,
        cost_per_customer=req.cost_per_customer,
        assumed_success_rate=req.assumed_success_rate,
        discount_pct=req.discount_pct,
        clv_horizon_months=req.clv_horizon_months,
        strategy_name=req.strategy_type,
    )
    result = optimize_retention_allocation(customers, params)

    if req.save_scenario:
        scenario = BusinessScenario(
            user_id=current_user.id,
            scenario_name=req.scenario_name,
            strategy_type=req.strategy_type,
            budget=req.budget,
            targeting_threshold=req.targeting_threshold,
            cost_per_customer=req.cost_per_customer,
            assumed_success_rate=req.assumed_success_rate,
            discount_pct=req.discount_pct,
            expected_revenue_recovered=result["expected_revenue_recovered"],
            expected_roi_pct=result["roi_pct"],
            customers_targeted=result["customers_targeted"],
        )
        db.add(scenario)
        db.add(AuditLog(user_id=current_user.id, action="RUN_SIMULATION", resource="business_scenarios", details=req.scenario_name))
        db.commit()

    return result


@router.get("/compare")
def compare_strategies(
    budget: float = 15000.0,
    horizon_months: int = 12,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    customers = _load_opt_customers(db)
    return compare_three_strategies(customers, base_budget=budget, clv_horizon_months=horizon_months)


@router.get("/scenarios")
def list_user_scenarios(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """User-isolated saved business scenarios."""
    rows = (
        db.query(BusinessScenario)
        .filter(BusinessScenario.user_id == current_user.id)
        .order_by(BusinessScenario.created_at.desc())
        .limit(20)
        .all()
    )
    return [
        {
            "scenario_id": s.scenario_id,
            "scenario_name": s.scenario_name,
            "strategy_type": s.strategy_type,
            "budget": s.budget,
            "targeting_threshold": s.targeting_threshold,
            "assumed_success_rate": s.assumed_success_rate,
            "expected_revenue_recovered": s.expected_revenue_recovered,
            "expected_roi_pct": s.expected_roi_pct,
            "customers_targeted": s.customers_targeted,
            "created_at": s.created_at.isoformat(),
        }
        for s in rows
    ]
