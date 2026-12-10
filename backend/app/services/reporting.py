"""
RETENX Business Report Generation Service (PDF, Excel, CSV).

Generates executive-ready downloadable reports grounded in live database
metrics, ML model evaluation results, and optimization scenarios.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

import openpyxl
from openpyxl.styles import Font, PatternFill
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from ai_assistant.assistant import gather_grounded_context
from backend.app.core.config import get_settings
from backend.app.models.tables import ChurnPrediction, Customer, ModelVersion, Subscription


def generate_executive_csv(db: Session, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = (
        db.query(
            Customer.customer_id,
            Customer.value_tier,
            Customer.tariff_plan_label,
            Customer.status_label,
            Customer.subscription_length,
            Customer.complains,
            Customer.customer_value,
            Customer.engagement_score,
            Customer.churn_actual,
            Subscription.monthly_recurring_revenue,
            ChurnPrediction.churn_probability,
            ChurnPrediction.risk_tier,
            ChurnPrediction.expected_revenue_at_risk,
        )
        .outerjoin(Subscription, Customer.customer_id == Subscription.customer_id)
        .outerjoin(ChurnPrediction, Customer.customer_id == ChurnPrediction.customer_id)
        .all()
    )
    df = pd.DataFrame(rows, columns=[
        "customer_id", "value_tier", "tariff_plan", "status",
        "subscription_length", "complains", "customer_value",
        "engagement_score", "churn_actual", "mrr",
        "churn_probability", "risk_tier", "expected_6m_revenue_at_risk",
    ])
    out_path = out_dir / "RETENX_Customer_Risk_Report.csv"
    df.to_csv(out_path, index=False)
    return out_path


def generate_executive_excel(db: Session, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    ctx = gather_grounded_context(db)

    wb = openpyxl.Workbook()
    ws_kpi = wb.active
    ws_kpi.title = "Executive KPIs"
    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    ws_kpi.append(["Metric", "Value", "Source / Notes"])
    for cell in ws_kpi[1]:
        cell.fill = header_fill
        cell.font = header_font

    kpi_rows = [
        ["Total Customers", ctx["total_customers"], "UCI Iranian Churn Dataset"],
        ["Active Customers", ctx["active_customers"], "UCI Iranian Churn Dataset"],
        ["Churned Customers", ctx["churned_customers"], "UCI Iranian Churn Dataset"],
        ["Churn Rate (%)", ctx["churn_rate_pct"], "Computed from churn_actual"],
        ["Retention Rate (%)", ctx["retention_rate_pct"], "100 - Churn Rate"],
        ["Active MRR ($)", ctx["active_mrr"], "SYNTHETIC_DEMO subscription layer"],
        ["ARPU ($)", ctx["arpu"], "SYNTHETIC_DEMO subscription layer"],
        ["High/Critical Risk Customers", ctx["high_and_critical_risk_customers"], f"Model: {ctx['selected_model']['name']}"],
        ["6-Month Expected Revenue at Risk ($)", ctx["total_6m_expected_revenue_at_risk"], "prob * MRR * 6 (Synthetic MRR)"],
    ]
    for r in kpi_rows:
        ws_kpi.append(r)

    ws_seg = wb.create_sheet("Segment Breakdown")
    ws_seg.append(["Value Tier", "Customers", "MRR ($)", "Churn Rate (%)"])
    for cell in ws_seg[1]:
        cell.fill = header_fill
        cell.font = header_font
    for s in ctx["segments"]:
        ws_seg.append([s["value_tier"], s["customers"], s["mrr"], s["churn_rate_pct"]])

    ws_ml = wb.create_sheet("ML Model Comparison")
    ws_ml.append(["Model Name", "Accuracy", "Precision", "Recall", "F1 Score", "ROC-AUC", "PR-AUC", "Selected"])
    for cell in ws_ml[1]:
        cell.fill = header_fill
        cell.font = header_font
    for m in db.query(ModelVersion).all():
        ws_ml.append([m.model_name, m.accuracy, m.precision, m.recall, m.f1_score, m.roc_auc, m.pr_auc, m.is_selected])

    for ws in [ws_kpi, ws_seg, ws_ml]:
        for col in ws.columns:
            max_len = max(len(str(c.value or "")) for c in col)
            ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 48)

    out_path = out_dir / "RETENX_Executive_Analytics_Workbook.xlsx"
    wb.save(out_path)
    return out_path


def generate_executive_pdf(db: Session, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    ctx = gather_grounded_context(db)
    out_path = out_dir / "RETENX_Executive_Intelligence_Report.pdf"

    doc = SimpleDocTemplate(str(out_path), pagesize=letter)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("RETENX — Customer Intelligence & Revenue Optimization Report", styles["Title"]))
    elements.append(Paragraph(f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}", styles["Normal"]))
    elements.append(Spacer(1, 14))

    elements.append(Paragraph("1. Executive KPI Summary", styles["Heading2"]))
    kpi_data = [
        ["Metric", "Measured Value"],
        ["Total Customers (UCI)", str(ctx["total_customers"])],
        ["Active Customers", str(ctx["active_customers"])],
        ["Historical Churn Rate", f"{ctx['churn_rate_pct']}%"],
        ["Active Monthly Recurring Revenue (Synthetic Demo)", f"${ctx['active_mrr']:,.2f}"],
        ["Average Revenue Per User (Synthetic Demo)", f"${ctx['arpu']:,.2f}"],
        ["High & Critical Risk Customers", str(ctx["high_and_critical_risk_customers"])],
        ["6-Month Expected Revenue at Risk (Synthetic Demo)", f"${ctx['total_6m_expected_revenue_at_risk']:,.2f}"],
    ]
    t1 = Table(kpi_data, colWidths=[300, 180])
    t1.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(t1)
    elements.append(Spacer(1, 14))

    elements.append(Paragraph("2. Segment Performance", styles["Heading2"]))
    seg_data = [["Value Tier", "Customers", "MRR ($)", "Churn Rate (%)"]] + [
        [s["value_tier"], str(s["customers"]), f"${s['mrr']:,.2f}", f"{s['churn_rate_pct']}%"]
        for s in ctx["segments"]
    ]
    t2 = Table(seg_data, colWidths=[120, 100, 140, 120])
    t2.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0d9488")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(t2)
    elements.append(Spacer(1, 14))

    elements.append(Paragraph("3. Analytical & Causal Disclaimer", styles["Heading2"]))
    elements.append(Paragraph(
        "Subscriber behavior and churn labels originate from the UCI Iranian Churn dataset (3,150 records). "
        "MRR, transactional history (105,000+ records), and campaign ROI figures are synthetic demo layers. "
        "ML probabilities and SHAP values reflect statistical associations, not proven causal effects.",
        styles["Normal"],
    ))

    doc.build(elements)
    return out_path
