from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from backend.app.database import get_db
from backend.app.models.shipment import Shipment
from backend.app.services.document_generator import DocumentGenerator
from backend.app.services.auth_service import get_current_user
from backend.app.models.user import User

router = APIRouter(prefix="/reports", tags=["Documentation & Reports"])

@router.get("/bill-of-lading/{shipment_id}")
def download_bill_of_lading(
    shipment_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    shipment = db.query(Shipment).filter(Shipment.shipment_id == shipment_id.upper()).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")
        
    pdf_buffer = DocumentGenerator.generate_bill_of_lading(shipment)
    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=BillOfLading_{shipment.booking_number}.pdf"}
    )

@router.get("/delivery-order/{shipment_id}")
def download_delivery_order(
    shipment_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    shipment = db.query(Shipment).filter(Shipment.shipment_id == shipment_id.upper()).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")
        
    pdf_buffer = DocumentGenerator.generate_delivery_order(shipment)
    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=DeliveryOrder_{shipment.booking_number}.pdf"}
    )

@router.get("/invoice/{shipment_id}")
def download_invoice(
    shipment_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    shipment = db.query(Shipment).filter(Shipment.shipment_id == shipment_id.upper()).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")
        
    pdf_buffer = DocumentGenerator.generate_invoice(shipment)
    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=Invoice_{shipment.booking_number}.pdf"}
    )

@router.get("/summary/{shipment_id}")
def download_summary(
    shipment_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    shipment = db.query(Shipment).filter(Shipment.shipment_id == shipment_id.upper()).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")
        
    pdf_buffer = DocumentGenerator.generate_shipment_summary(shipment)
    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=ShipmentSummary_{shipment.shipment_id}.pdf"}
    )

@router.get("/export-excel")
def download_excel_report(
    report_type: str = Query(..., description="revenue, delayed, daily, weekly, monthly, general"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    now = datetime.now()
    query = db.query(Shipment)
    
    if report_type == "revenue":
        # All shipments with freight charges
        shipments = query.filter(Shipment.status != "Cancelled").order_by(Shipment.etd.desc()).all()
        
    elif report_type == "delayed":
        # Delayed shipments
        shipments = query.filter(Shipment.status == "Delayed").order_by(Shipment.etd.desc()).all()
        
    elif report_type == "daily":
        # Today's shipments
        start_of_today = datetime(now.year, now.month, now.day)
        shipments = query.filter(Shipment.etd >= start_of_today).order_by(Shipment.etd.desc()).all()
        
    elif report_type == "weekly":
        # Last 7 days
        start_of_week = now - timedelta(days=7)
        shipments = query.filter(Shipment.etd >= start_of_week).order_by(Shipment.etd.desc()).all()
        
    elif report_type == "monthly":
        # Last 30 days
        start_of_month = now - timedelta(days=30)
        shipments = query.filter(Shipment.etd >= start_of_month).order_by(Shipment.etd.desc()).all()
        
    else: # general / default
        shipments = query.order_by(Shipment.etd.desc()).limit(200).all()

    # Generate Excel
    excel_buffer = DocumentGenerator.generate_excel_report(report_type, shipments)
    
    filename = f"ShipOpsReport_{report_type}_{now.strftime('%Y%m%d')}.xlsx"
    return StreamingResponse(
        excel_buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
