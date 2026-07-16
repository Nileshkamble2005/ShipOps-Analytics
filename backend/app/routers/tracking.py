from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from datetime import datetime
from backend.app.database import get_db
from backend.app.models.shipment import Shipment
from backend.app.models.container import Container
from backend.app.models.port import Port
from backend.app.services.data_generator import get_port_coords, PORTS_DATA, calculate_distance
from backend.app.services.auth_service import get_current_user
from backend.app.models.user import User

router = APIRouter(prefix="/tracking", tags=["Tracking Module"])

# Maritime coordinates for transit hubs (chokepoints)
ENGLISH_CHANNEL = (50.3, -1.5)
GIBRALTAR = (35.95, -5.60)
SUEZ_NORTH = (31.26, 32.30)
SUEZ_SOUTH = (29.93, 32.55)
BAB_EL_MANDEB = (12.59, 43.34)
HORMUZ = (26.56, 56.45)
SRI_LANKA = (5.9, 80.5)
SINGAPORE = (1.35, 103.82)
CAPE_TOWN = (-34.36, 18.49)
PANAMA = (9.08, -79.68)
MID_ATLANTIC = (15.0, -35.0)
MID_PACIFIC = (32.0, -165.0)

def get_port_region(code):
    if code in ["NLRTM", "DEHAM", "GBFXT", "BEZEE"]:
        return "EUR"
    elif code in ["EGPSD"]:
        return "SUEZ"
    elif code in ["AEDXB"]:
        return "GULF"
    elif code in ["INBOM"]:
        return "IND_W"
    elif code in ["INMAA"]:
        return "IND_E"
    elif code in ["SGSIN", "MYPKG"]:
        return "SEA"
    elif code in ["CNHGH", "CNSZN", "KRBUS", "HKHKG", "JPTYO"]:
        return "EAS"
    elif code in ["AUSYD"]:
        return "AUS"
    elif code in ["ZADUR"]:
        return "AFR"
    elif code in ["BRSSZ"]:
        return "SAM"
    elif code in ["USNYC"]:
        return "USE"
    elif code in ["USLAX"]:
        return "USW"
    return "UNKNOWN"

def get_sea_route_points(o_code, o_lat, o_lon, d_code, d_lat, d_lon):
    o_reg = get_port_region(o_code)
    d_reg = get_port_region(d_code)
    
    path = [(o_lat, o_lon)]
    
    is_suez_route = False
    west_regs = ["EUR", "USE"]
    east_regs = ["GULF", "IND_W", "IND_E", "SEA", "EAS", "AUS"]
    
    if (o_reg in west_regs and d_reg in east_regs) or (o_reg in east_regs and d_reg in west_regs):
        is_suez_route = True
        
    if is_suez_route:
        if o_reg in west_regs:
            if o_reg == "USE":
                path.append(MID_ATLANTIC)
            path.extend([ENGLISH_CHANNEL, GIBRALTAR, SUEZ_NORTH, SUEZ_SOUTH, BAB_EL_MANDEB])
            if d_reg == "GULF":
                path.append(HORMUZ)
            elif d_reg in ["IND_E", "SEA", "EAS", "AUS"]:
                path.append(SRI_LANKA)
                if d_reg in ["SEA", "EAS", "AUS"]:
                    path.append(SINGAPORE)
        else:
            if o_reg == "GULF":
                path.append(HORMUZ)
            elif o_reg in ["IND_E", "SEA", "EAS", "AUS"]:
                if o_reg in ["SEA", "EAS", "AUS"]:
                    path.append(SINGAPORE)
                path.append(SRI_LANKA)
            path.extend([BAB_EL_MANDEB, SUEZ_SOUTH, SUEZ_NORTH, GIBRALTAR, ENGLISH_CHANNEL])
            if d_reg == "USE":
                path.append(MID_ATLANTIC)
                
    elif (o_reg == "SAM" and d_reg in ["SEA", "EAS", "AUS"]) or (o_reg in ["SEA", "EAS", "AUS"] and d_reg == "SAM"):
        if o_reg == "SAM":
            path.extend([CAPE_TOWN, SRI_LANKA, SINGAPORE])
        else:
            path.extend([SINGAPORE, SRI_LANKA, CAPE_TOWN])
            
    elif (o_reg == "SAM" and d_reg in ["EUR", "USE"]) or (o_reg in ["EUR", "USE"] and d_reg == "SAM"):
        if o_reg == "SAM":
            path.append(MID_ATLANTIC)
            if d_reg == "EUR":
                path.extend([GIBRALTAR, ENGLISH_CHANNEL])
        else:
            if o_reg == "EUR":
                path.extend([ENGLISH_CHANNEL, GIBRALTAR])
            path.append(MID_ATLANTIC)
            
    elif (o_reg == "USW" and d_reg in ["SEA", "EAS", "AUS"]) or (o_reg in ["SEA", "EAS", "AUS"] and d_reg == "USW"):
        path.append(MID_PACIFIC)
        if o_reg in ["SEA", "EAS", "AUS"]:
            if o_reg in ["SEA", "AUS"]:
                path.insert(1, SINGAPORE)
        else:
            if d_reg in ["SEA", "AUS"]:
                path.append(SINGAPORE)

    elif (o_reg == "GULF" and d_reg in ["SEA", "EAS", "AUS"]) or (o_reg in ["SEA", "EAS", "AUS"] and d_reg == "GULF"):
        if o_reg == "GULF":
            path.extend([HORMUZ, SRI_LANKA, SINGAPORE])
        else:
            path.extend([SINGAPORE, SRI_LANKA, HORMUZ])

    elif (o_reg == "IND_W" and d_reg in ["SEA", "EAS", "AUS"]) or (o_reg in ["SEA", "EAS", "AUS"] and d_reg == "IND_W"):
        if o_reg == "IND_W":
            path.extend([SRI_LANKA, SINGAPORE])
        else:
            path.extend([SINGAPORE, SRI_LANKA])

    elif (o_reg == "IND_E" and d_reg in ["SEA", "EAS", "AUS"]) or (o_reg in ["SEA", "EAS", "AUS"] and d_reg == "IND_E"):
        if o_reg == "IND_E":
            path.append(SINGAPORE)
        else:
            path.append(SINGAPORE)

    elif (o_reg == "AFR" and d_reg in ["EUR", "USE"]) or (o_reg in ["EUR", "USE"] and d_reg == "AFR"):
        if o_reg == "AFR":
            path.extend([CAPE_TOWN, MID_ATLANTIC])
            if d_reg == "EUR":
                path.extend([GIBRALTAR, ENGLISH_CHANNEL])
        else:
            if o_reg == "EUR":
                path.extend([ENGLISH_CHANNEL, GIBRALTAR])
            path.extend([MID_ATLANTIC, CAPE_TOWN])

    elif (o_reg == "AFR" and d_reg in ["SEA", "EAS", "AUS"]) or (o_reg in ["SEA", "EAS", "AUS"] and d_reg == "AFR"):
        if o_reg == "AFR":
            path.extend([SRI_LANKA, SINGAPORE])
        else:
            path.extend([SINGAPORE, SRI_LANKA])
            
    cleaned_path = []
    for pt in path:
        if not cleaned_path or cleaned_path[-1] != pt:
            cleaned_path.append(pt)
            
    dest_pt = (d_lat, d_lon)
    if cleaned_path[-1] != dest_pt:
        cleaned_path.append(dest_pt)
        
    return cleaned_path

@router.get("")
def track_shipment(
    q: str = Query(..., description="Shipment ID, Booking Number, or Container Number"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query_str = q.strip().upper()
    
    shipment = db.query(Shipment).filter(Shipment.shipment_id == query_str).first()
    if not shipment:
        shipment = db.query(Shipment).filter(Shipment.booking_number == query_str).first()
    if not shipment:
        shipment = db.query(Shipment).filter(Shipment.container_number == query_str).first()
        
    if not shipment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="No active shipment found matching the provided tracking reference."
        )
        
    o_lat, o_lon = get_port_coords(shipment.origin_port_code)
    d_lat, d_lon = get_port_coords(shipment.destination_port_code)
    
    now = datetime.now()
    total_time = (shipment.eta - shipment.etd).total_seconds()
    elapsed_time = (now - shipment.etd).total_seconds()
    
    # Resolve full sea waypoints
    waypoints = get_sea_route_points(
        shipment.origin_port_code, o_lat, o_lon,
        shipment.destination_port_code, d_lat, d_lon
    )
    
    # Compute segments and total path distance
    segments = []
    total_dist = 0.0
    for i in range(len(waypoints) - 1):
        p1 = waypoints[i]
        p2 = waypoints[i+1]
        dist = calculate_distance(p1[0], p1[1], p2[0], p2[1])
        segments.append((p1, p2, dist))
        total_dist += dist

    if shipment.status == "Booked":
        progress = 0.0
        current_lat, current_lon = o_lat, o_lon
    elif shipment.status in ["Delivered", "Cancelled"]:
        progress = 1.0
        current_lat, current_lon = d_lat, d_lon
    elif shipment.status in ["At Port", "Customs Clearance"]:
        progress = 0.90
        current_lat, current_lon = d_lat, d_lon
    else: # "In Transit" or "Delayed"
        if total_time > 0:
            progress = max(0.05, min(0.85, elapsed_time / total_time))
        else:
            progress = 0.5
            
        # Place ship along the sea route segments
        if total_dist == 0:
            current_lat, current_lon = o_lat, o_lon
        else:
            target_dist = progress * total_dist
            accum_dist = 0.0
            current_lat, current_lon = o_lat, o_lon
            
            for p1, p2, dist in segments:
                if accum_dist + dist >= target_dist:
                    seg_progress = (target_dist - accum_dist) / dist if dist > 0 else 0.0
                    current_lat = p1[0] + (p2[0] - p1[0]) * seg_progress
                    current_lon = p1[1] + (p2[1] - p1[1]) * seg_progress
                    break
                accum_dist += dist
            else:
                current_lat, current_lon = waypoints[-1][0], waypoints[-1][1]

    delay_days = 0
    if shipment.status == "Delayed":
        delay_days = max(1, (shipment.eta - shipment.etd).days - 5)

    timeline = [
        {
            "status": "Booked",
            "title": "Booking Confirmed",
            "description": f"Shipment booked for vessel '{shipment.vessel_name}'.",
            "timestamp": shipment.created_at.strftime('%Y-%m-%d %H:%M'),
            "completed": True
        },
        {
            "status": "In Transit",
            "title": "Vessel Departed",
            "description": f"Departed origin port '{shipment.origin_port_code}' on vessel '{shipment.vessel_name}'.",
            "timestamp": shipment.etd.strftime('%Y-%m-%d %H:%M'),
            "completed": now >= shipment.etd and shipment.status not in ["Booked", "Cancelled"]
        },
        {
            "status": "At Port",
            "title": "Arrived at Destination",
            "description": f"Vessel anchored at destination port '{shipment.destination_port_code}'.",
            "timestamp": shipment.eta.strftime('%Y-%m-%d %H:%M') if now >= shipment.eta else "Pending Voyage",
            "completed": shipment.status in ["At Port", "Customs Clearance", "Delivered"]
        },
        {
            "status": "Customs Clearance",
            "title": "Customs Clearance",
            "description": "Cargo undergoing documentation check and import clearance.",
            "timestamp": shipment.eta.strftime('%Y-%m-%d %H:%M') if now >= shipment.eta else "Pending Arrival",
            "completed": shipment.status in ["Customs Clearance", "Delivered"]
        },
        {
            "status": "Delivered",
            "title": "Cargo Released",
            "description": "Cargo cleared and Gate Pass generated for Delivery Order release.",
            "timestamp": shipment.eta.strftime('%Y-%m-%d %H:%M') if now >= shipment.eta else "Pending Release",
            "completed": shipment.status == "Delivered"
        }
    ]

    # Find origin/dest names
    origin_name = "Origin Port"
    dest_name = "Destination Port"
    for p in PORTS_DATA:
        if p["port_code"] == shipment.origin_port_code:
            origin_name = p["port_name"]
        if p["port_code"] == shipment.destination_port_code:
            dest_name = p["port_name"]

    return {
        "shipment_id": shipment.shipment_id,
        "booking_number": shipment.booking_number,
        "container_number": shipment.container_number,
        "vessel_name": shipment.vessel_name,
        "status": shipment.status,
        "progress": round(progress * 100, 1),
        "delay_days": delay_days,
        "origin_port": {"code": shipment.origin_port_code, "name": origin_name, "lat": o_lat, "lon": o_lon},
        "destination_port": {"code": shipment.destination_port_code, "name": dest_name, "lat": d_lat, "lon": d_lon},
        "current_coordinates": {"lat": round(current_lat, 4), "lon": round(current_lon, 4)},
        "route_waypoints": [{"lat": round(p[0], 4), "lon": round(p[1], 4)} for p in waypoints],
        "timeline": timeline,
        "etd": shipment.etd.isoformat(),
        "eta": shipment.eta.isoformat()
    }
