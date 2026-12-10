"""Report Export (PDF, Excel, CSV) and Secure Customer Data Upload Endpoints."""

from __future__ import annotations

import io
from pathlib import Path

import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.app.core.config import get_settings
from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.tables import AuditLog, Customer, User
from backend.app.services.reporting import (
    generate_executive_csv,
    generate_executive_excel,
    generate_executive_pdf,
)

router = APIRouter(prefix="/api/reports", tags=["Reports & Data Upload"])


@router.get("/export/{fmt}")
def export_report(
    fmt: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    out_dir = Path(get_settings().REPORTS_DIR)
    fmt_lower = fmt.lower()
    if fmt_lower == "pdf":
        path = generate_executive_pdf(db, out_dir)
        media = "application/pdf"
    elif fmt_lower in ("xlsx", "excel"):
        path = generate_executive_excel(db, out_dir)
        media = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    elif fmt_lower == "csv":
        path = generate_executive_csv(db, out_dir)
        media = "text/csv"
    else:
        raise HTTPException(status_code=400, detail="Unsupported format. Use pdf, xlsx, or csv.")

    db.add(AuditLog(user_id=current_user.id, action="EXPORT_REPORT", resource=fmt_lower, details=path.name))
    db.commit()
    return FileResponse(path=str(path), filename=path.name, media_type=media)


@router.post("/upload-customers")
async def upload_customers_csv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted.")

    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File size exceeds 5 MB limit.")

    try:
        df = pd.read_csv(io.BytesIO(content))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid CSV file: {exc}")

    required = {"age", "subscription_length", "charge_amount", "seconds_of_use", "frequency_of_use", "complains"}
    missing = required - set(df.columns)
    if missing:
        raise HTTPException(status_code=400, detail=f"Missing required columns: {sorted(missing)}")

    inserted = 0
    for idx, r in df.head(500).iterrows():
        cid = f"UPL-{current_user.id}-{idx+1:05d}"
        if db.query(Customer).filter(Customer.customer_id == cid).first():
            continue
        db.add(
            Customer(
                customer_id=cid,
                owner_user_id=current_user.id,
                age=int(r.get("age", 30)),
                age_group=int(r.get("age_group", 3)),
                tariff_plan=int(r.get("tariff_plan", 1)),
                tariff_plan_label="Contractual" if int(r.get("tariff_plan", 1)) == 2 else "Pay-As-You-Go",
                status=int(r.get("status", 1)),
                status_label="Active" if int(r.get("status", 1)) == 1 else "Non-Active",
                subscription_length=int(r.get("subscription_length", 12)),
                tenure_bucket="13-24m",
                charge_amount=int(r.get("charge_amount", 2)),
                call_failure=int(r.get("call_failure", 0)),
                complains=int(r.get("complains", 0)),
                seconds_of_use=int(r.get("seconds_of_use", 1000)),
                frequency_of_use=int(r.get("frequency_of_use", 20)),
                frequency_of_sms=int(r.get("frequency_of_sms", 10)),
                distinct_called_numbers=int(r.get("distinct_called_numbers", 10)),
                customer_value=float(r.get("customer_value", 250.0)),
                value_tier="Silver",
                engagement_score=50.0,
                churn_actual=int(r.get("churn", 0)),
                data_source=f"USER_UPLOAD_{current_user.id}",
            )
        )
        inserted += 1

    db.add(AuditLog(user_id=current_user.id, action="UPLOAD_CUSTOMERS", resource="customers", details=f"Uploaded {inserted} rows"))
    db.commit()
    return {"status": "success", "rows_inserted": inserted, "owner_user_id": current_user.id}
