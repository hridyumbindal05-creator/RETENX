"""Pydantic v2 Request and Response Schemas for RETENX API."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class UserRegisterRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    full_name: str = Field(..., min_length=2, max_length=120)
    password: str = Field(..., min_length=8, max_length=128)


class UserLoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Dict[str, Any]


class ChurnPredictRequest(BaseModel):
    call_failure: int = Field(0, ge=0, le=100)
    complains: int = Field(0, ge=0, le=1)
    subscription_length: int = Field(18, ge=1, le=120)
    charge_amount: int = Field(2, ge=0, le=10)
    seconds_of_use: int = Field(3500, ge=0, le=50000)
    frequency_of_use: int = Field(55, ge=0, le=1000)
    frequency_of_sms: int = Field(30, ge=0, le=2000)
    distinct_called_numbers: int = Field(20, ge=0, le=500)
    age_group: int = Field(3, ge=1, le=5)
    tariff_plan: int = Field(1, ge=1, le=2)
    status: int = Field(1, ge=1, le=2)
    age: int = Field(32, ge=15, le=100)
    customer_value: float = Field(450.0, ge=0.0, le=10000.0)


class BatchPredictRequest(BaseModel):
    customers: List[ChurnPredictRequest]


class SimulationRequest(BaseModel):
    scenario_name: str = Field("Custom Retention Strategy", min_length=2, max_length=120)
    strategy_type: str = Field("Balanced", max_length=40)
    budget: float = Field(15000.0, ge=100.0, le=1000000.0)
    targeting_threshold: float = Field(0.40, ge=0.05, le=0.95)
    cost_per_customer: float = Field(25.0, ge=1.0, le=500.0)
    assumed_success_rate: float = Field(0.35, ge=0.05, le=0.95)
    discount_pct: float = Field(15.0, ge=0.0, le=60.0)
    clv_horizon_months: int = Field(12, ge=1, le=36)
    save_scenario: bool = True


class AIAssistantRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=1000)
