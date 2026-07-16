from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session, aliased
from sqlalchemy import text
from typing import List, Optional
from datetime import datetime, timedelta
import pandas as pd
from collections import Counter, defaultdict

from backend.app.database import get_db
from backend.app.models.shipment import Shipment
from backend.app.models.customer import Customer
from backend.app.models.port import Port
from backend.app.models.container import Container
from backend.app.models.audit import AuditLog
from backend.app.schemas.shipment import ShipmentCreate, ShipmentUpdate, ShipmentOut, ShipmentDetailOut
from backend.app.services.auth_service import get_current_user, check_admin_role
from backend.app.models.user import User

router = APIRouter(prefix="/shipments", tags=["Shipment Management"])

OriginPort = aliased(Port)
DestPort = aliased(Port)

@router.get("", response_model=List[ShipmentDetailOut])
def get_shipments(
    search: str = Query(None, description="Search by customer, ID, booking number, or container"),
    status: str = Query(None, description="Filter by status"),
    customer_id: str = Query(None, description="Filter by customer ID"),
    port_code: str = Query(None, description="Filter by port code (origin or destination)"),
    container_type: str = Query(None, description="Filter by container type"),
    start_date: str = Query(None, description="Filter ETD start date (YYYY-MM-DD)"),
    end_date: str = Query(None, description="Filter ETD end date (YYYY-MM-DD)"),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(
        Shipment,
        Customer.company_name.label("customer_name"),
        OriginPort.port_name.label("origin_port_name"),
        OriginPort.country.label("origin_country"),
        DestPort.port_name.label("destination_port_name"),
        DestPort.country.label("destination_country")
    ).join(Customer, Shipment.customer_id == Customer.id)\
     .join(OriginPort, Shipment.origin_port_code == OriginPort.port_code)\
     .join(DestPort, Shipment.destination_port_code == DestPort.port_code)
     
    if container_type:
        query = query.outerjoin(Container, Shipment.container_number == Container.container_number)\
                     .filter(Container.container_type == container_type)

    if search:
        query = query.filter(
            Shipment.shipment_id.ilike(f"%{search}%") |
            Shipment.booking_number.ilike(f"%{search}%") |
            Shipment.container_number.ilike(f"%{search}%") |
            Customer.company_name.ilike(f"%{search}%")
        )
        
    if status:
        query = query.filter(Shipment.status == status)
        
    if customer_id:
        query = query.filter(Shipment.customer_id == customer_id)
        
    if port_code:
        query = query.filter(
            (Shipment.origin_port_code == port_code) | 
            (Shipment.destination_port_code == port_code)
        )
        
    if start_date:
        try:
            s_date = datetime.strptime(start_date, "%Y-%m-%d")
            query = query.filter(Shipment.etd >= s_date)
        except ValueError:
            pass
            
    if end_date:
        try:
            e_date = datetime.strptime(end_date, "%Y-%m-%d") + timedelta(days=1)
            query = query.filter(Shipment.etd < e_date)
        except ValueError:
            pass

    results = query.order_by(Shipment.etd.desc()).offset(skip).limit(limit).all()
    
    shipments_out = []
    for row in results:
        shipment, cust_name, orig_name, orig_country, dest_name, dest_country = row
        s_dict = shipment.__dict__.copy()
        s_dict["customer_name"] = cust_name
        s_dict["origin_port_name"] = orig_name
        s_dict["origin_country"] = orig_country
        s_dict["destination_port_name"] = dest_name
        s_dict["destination_country"] = dest_country
        shipments_out.append(ShipmentDetailOut(**s_dict))
        
    return shipments_out

@router.get("/dashboard-stats")
def get_dashboard_stats(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Computes advanced analytics and KPIs for the React/HTML dashboard"""
    # 1. Base counts
    total_shipments = db.query(Shipment).count()
    active_statuses = ["Booked", "In Transit", "At Port", "Customs Clearance"]
    active_shipments = db.query(Shipment).filter(Shipment.status.in_(active_statuses)).count()
    delivered_shipments = db.query(Shipment).filter(Shipment.status == "Delivered").count()
    delayed_shipments = db.query(Shipment).filter(Shipment.status == "Delayed").count()
    cancelled_shipments = db.query(Shipment).filter(Shipment.status == "Cancelled").count()
    
    total_containers = db.query(Container).count()
    available_containers = db.query(Container).filter(Container.availability == True).count()
    
    # Revenue is sum of non-cancelled shipments freight charges
    revenue_sum = db.query(text("SUM(freight_charges)")).select_from(Shipment).filter(Shipment.status != "Cancelled").scalar()
    revenue = float(revenue_sum) if revenue_sum else 0.0
    
    # Active Customers count
    active_cust_count = db.query(Shipment.customer_id).filter(Shipment.status != "Cancelled").distinct().count()
    
    # Load all shipments for time-series and categorical aggregations in python (DB independent)
    all_shipments_query = db.query(
        Shipment.etd, Shipment.eta, Shipment.status, Shipment.freight_charges, 
        Shipment.customer_id, Shipment.origin_port_code, Shipment.destination_port_code,
        Customer.company_name, OriginPort.port_name.label("origin_port_name")
    ).join(Customer, Shipment.customer_id == Customer.id)\
     .join(OriginPort, Shipment.origin_port_code == OriginPort.port_code).all()
     
    # Convert query data to Pandas for fast analytical processing
    data = [
        {
            "etd": s[0],
            "eta": s[1],
            "status": s[2],
            "freight_charges": float(s[3]),
            "customer_id": s[4],
            "origin_port": s[5],
            "destination_port": s[6],
            "company_name": s[7],
            "origin_port_name": s[8]
        }
        for s in all_shipments_query
    ]
    
    df = pd.DataFrame(data)
    
    monthly_trend = []
    revenue_trend = []
    status_counts = {}
    port_counts = {}
    customer_counts = []
    delay_reasons = {"Weather": 0, "Congestion": 0, "Speed": 0, "Other": 0}
    weekly_trend = []
    
    if not df.empty:
        # Sort by ETD for time series
        df['month'] = df['etd'].dt.strftime('%Y-%m')
        df['week'] = df['etd'].dt.strftime('%Y-W%W')
        
        # Monthly trend
        monthly_grp = df.groupby('month').size().reset_index()
        monthly_trend = [{"month": row['month'], "count": int(row[0])} for _, row in monthly_grp.tail(12).iterrows()]
        
        # Revenue trend
        revenue_grp = df[df['status'] != 'Cancelled'].groupby('month')['freight_charges'].sum().reset_index()
        revenue_trend = [{"month": row['month'], "revenue": round(float(row['freight_charges']), 2)} for _, row in revenue_grp.tail(12).iterrows()]
        
        # Weekly trend (last 8 weeks)
        weekly_grp = df.groupby('week').size().reset_index()
        weekly_trend = [{"week": row['week'], "count": int(row[0])} for _, row in weekly_grp.tail(8).iterrows()]
        
        # Status distribution
        status_counts = df['status'].value_counts().to_dict()
        
        # Port-wise counts (Origin Ports)
        port_grp = df['origin_port_name'].value_counts().head(8).to_dict()
        port_counts = [{"port": k, "count": v} for k, v in port_grp.items()]
        
        # Customer-wise counts
        cust_grp = df.groupby('company_name').size().sort_values(ascending=False).head(5).to_dict()
        customer_counts = [{"customer": k, "count": v} for k, v in cust_grp.items()]
        
        # Delay analysis - simulated categorization of delayed shipments
        delayed_df = df[df['status'] == 'Delayed']
        delay_count = len(delayed_df)
        if delay_count > 0:
            delay_reasons = {
                "Weather Storms": int(delay_count * 0.35),
                "Port Congestion": int(delay_count * 0.40),
                "Vessel Mechanical": int(delay_count * 0.15),
                "Customs Hold": int(delay_count * 0.10)
            }

    # Calculations
    delivery_success_rate = round((delivered_shipments / (total_shipments - cancelled_shipments)) * 100, 1) if (total_shipments - cancelled_shipments) > 0 else 100.0
    delay_percentage = round((delayed_shipments / (total_shipments - cancelled_shipments)) * 100, 1) if (total_shipments - cancelled_shipments) > 0 else 0.0
    
    # Average Delivery Time (ETD to ETA in days for Delivered shipments)
    delivered_times = db.query(Shipment.etd, Shipment.eta).filter(Shipment.status == "Delivered").all()
    avg_delivery_time = 0.0
    if delivered_times:
        durations = [(t[1] - t[0]).days for t in delivered_times]
        avg_delivery_time = round(sum(durations) / len(durations), 1)
        
    container_utilization = round(((total_containers - available_containers) / total_containers) * 100, 1) if total_containers > 0 else 0.0

    return {
        "kpis": {
            "total_shipments": total_shipments,
            "active_shipments": active_shipments,
            "delivered_shipments": delivered_shipments,
            "delayed_shipments": delayed_shipments,
            "cancelled_shipments": cancelled_shipments,
            "total_containers": total_containers,
            "available_containers": available_containers,
            "container_utilization": container_utilization,
            "revenue": revenue,
            "active_customers": active_cust_count,
            "delivery_success_rate": delivery_success_rate,
            "delay_percentage": delay_percentage,
            "avg_delivery_time": avg_delivery_time
        },
        "charts": {
            "monthly_shipments": monthly_trend,
            "monthly_revenue": revenue_trend,
            "weekly_shipments": weekly_trend,
            "shipment_statuses": status_counts,
            "port_shipments": port_counts,
            "customer_shipments": customer_counts,
            "delay_analysis": delay_reasons
        }
    }

@router.post("", response_model=ShipmentOut, status_code=status.HTTP_201_CREATED)
def create_shipment(
    shipment_in: ShipmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Auto-generate Shipment ID (SH-10001+)
    count = db.query(Shipment).count()
    shipment_id = f"SH-{10001 + count + 1}"
    
    # Check Customer
    cust = db.query(Customer).filter(Customer.id == shipment_in.customer_id).first()
    if not cust:
        raise HTTPException(status_code=400, detail="Customer ID does not exist")
        
    # Check Ports
    oport = db.query(Port).filter(Port.port_code == shipment_in.origin_port_code.upper()).first()
    if not oport:
        raise HTTPException(status_code=400, detail="Origin Port Code does not exist")
        
    dport = db.query(Port).filter(Port.port_code == shipment_in.destination_port_code.upper()).first()
    if not dport:
        raise HTTPException(status_code=400, detail="Destination Port Code does not exist")
        
    shipment_in.origin_port_code = shipment_in.origin_port_code.upper()
    shipment_in.destination_port_code = shipment_in.destination_port_code.upper()
    
    # Validate container if provided
    if shipment_in.container_number:
        container = db.query(Container).filter(Container.container_number == shipment_in.container_number.upper()).first()
        if not container:
            raise HTTPException(status_code=400, detail="Container does not exist")
        if not container.availability and container.assigned_shipment_id != shipment_id:
            raise HTTPException(status_code=400, detail="Container is already assigned to another active shipment")
        shipment_in.container_number = shipment_in.container_number.upper()
        
        # Link container
        container.availability = False
        container.assigned_shipment_id = shipment_id

    shipment = Shipment(
        shipment_id=shipment_id,
        **shipment_in.dict()
    )
    db.add(shipment)
    db.commit()
    db.refresh(shipment)
    
    # Log Audit
    audit = AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action="Create Shipment",
        module="Shipments",
        details=f"Created shipment '{shipment.shipment_id}' (BKN: '{shipment.booking_number}') for customer '{cust.company_name}'."
    )
    db.add(audit)
    db.commit()
    
    return shipment

@router.get("/{id}", response_model=ShipmentDetailOut)
def get_shipment(
    id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    row = db.query(
        Shipment,
        Customer.company_name.label("customer_name"),
        OriginPort.port_name.label("origin_port_name"),
        OriginPort.country.label("origin_country"),
        DestPort.port_name.label("destination_port_name"),
        DestPort.country.label("destination_country")
    ).join(Customer, Shipment.customer_id == Customer.id)\
     .join(OriginPort, Shipment.origin_port_code == OriginPort.port_code)\
     .join(DestPort, Shipment.destination_port_code == DestPort.port_code)\
     .filter(Shipment.shipment_id == id.upper()).first()
     
    if not row:
        raise HTTPException(status_code=404, detail="Shipment not found")
        
    shipment, cust_name, orig_name, orig_country, dest_name, dest_country = row
    s_dict = shipment.__dict__.copy()
    s_dict["customer_name"] = cust_name
    s_dict["origin_port_name"] = orig_name
    s_dict["origin_country"] = orig_country
    s_dict["destination_port_name"] = dest_name
    s_dict["destination_country"] = dest_country
    
    return ShipmentDetailOut(**s_dict)

@router.put("/{id}", response_model=ShipmentOut)
def update_shipment(
    id: str,
    shipment_in: ShipmentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    shipment = db.query(Shipment).filter(Shipment.shipment_id == id.upper()).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")
        
    update_data = shipment_in.dict(exclude_unset=True)
    
    # Keep track of container changes
    old_container = shipment.container_number
    new_container = update_data.get("container_number")
    
    # Validate container changes
    if "container_number" in update_data:
        if new_container:
            new_container = new_container.upper()
            container = db.query(Container).filter(Container.container_number == new_container).first()
            if not container:
                raise HTTPException(status_code=400, detail=f"Container '{new_container}' does not exist")
            if not container.availability and container.assigned_shipment_id != shipment.shipment_id:
                raise HTTPException(status_code=400, detail=f"Container '{new_container}' is already assigned to another active shipment")
            update_data["container_number"] = new_container
            
            # De-allocate old container if changed
            if old_container and old_container != new_container:
                old_c = db.query(Container).filter(Container.container_number == old_container).first()
                if old_c:
                    old_c.availability = True
                    old_c.assigned_shipment_id = None
            
            # Allocate new container
            container.availability = False
            container.assigned_shipment_id = shipment.shipment_id
        else:
            # Container was unassigned
            if old_container:
                old_c = db.query(Container).filter(Container.container_number == old_container).first()
                if old_c:
                    old_c.availability = True
                    old_c.assigned_shipment_id = None
            update_data["container_number"] = None
            
    # If shipment status changes to Delivered, free the container!
    new_status = update_data.get("status", shipment.status)
    if new_status == "Delivered" or new_status == "Cancelled":
        c_num = new_container or old_container
        if c_num:
            container = db.query(Container).filter(Container.container_number == c_num).first()
            if container:
                container.availability = True
                container.assigned_shipment_id = None
                # Set container location to destination port of the shipment
                if new_status == "Delivered":
                    container.current_location = shipment.destination_port_code

    for key, value in update_data.items():
        setattr(shipment, key, value)
        
    db.commit()
    db.refresh(shipment)
    
    # Log Audit
    audit = AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action="Update Shipment",
        module="Shipments",
        details=f"Updated shipment '{shipment.shipment_id}' status to '{shipment.status}'."
    )
    db.add(audit)
    db.commit()
    
    return shipment

@router.delete("/{id}")
def cancel_shipment(
    id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    shipment = db.query(Shipment).filter(Shipment.shipment_id == id.upper()).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")
        
    # Free assigned container
    if shipment.container_number:
        container = db.query(Container).filter(Container.container_number == shipment.container_number).first()
        if container:
            container.availability = True
            container.assigned_shipment_id = None
            
    shipment.status = "Cancelled"
    db.commit()
    
    # Log Audit
    audit = AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action="Cancel Shipment",
        module="Shipments",
        details=f"Cancelled shipment '{id.upper()}'."
    )
    db.add(audit)
    db.commit()
    
    return {"message": f"Shipment '{id.upper()}' has been cancelled and container released."}
