import random
import uuid
from datetime import datetime, timedelta
import math
import bcrypt
from sqlalchemy.orm import Session
from sqlalchemy import text
from backend.app.models.user import User
from backend.app.models.port import Port
from backend.app.models.customer import Customer
from backend.app.models.container import Container
from backend.app.models.shipment import Shipment
from backend.app.models.audit import AuditLog

# Port list with real geographic coordinates (lat, lon) for routing and distances
PORTS_DATA = [
    {"port_code": "USLAX", "port_name": "Port of Los Angeles", "country": "United States", "lat": 33.74, "lon": -118.26},
    {"port_code": "USNYC", "port_name": "Port of New York", "country": "United States", "lat": 40.67, "lon": -74.02},
    {"port_code": "CNHGH", "port_name": "Port of Shanghai", "country": "China", "lat": 31.23, "lon": 121.47},
    {"port_code": "CNSZN", "port_name": "Port of Shenzhen", "country": "China", "lat": 22.54, "lon": 114.06},
    {"port_code": "SGSIN", "port_name": "Port of Singapore", "country": "Singapore", "lat": 1.35, "lon": 103.82},
    {"port_code": "NLRTM", "port_name": "Port of Rotterdam", "country": "Netherlands", "lat": 51.92, "lon": 4.48},
    {"port_code": "DEHAM", "port_name": "Port of Hamburg", "country": "Germany", "lat": 53.55, "lon": 9.99},
    {"port_code": "KRBUS", "port_name": "Port of Busan", "country": "South Korea", "lat": 35.10, "lon": 129.04},
    {"port_code": "HKHKG", "port_name": "Port of Hong Kong", "country": "Hong Kong", "lat": 22.30, "lon": 114.16},
    {"port_code": "AEDXB", "port_name": "Port of Dubai", "country": "United Arab Emirates", "lat": 25.20, "lon": 55.27},
    {"port_code": "GBFXT", "port_name": "Port of Felixstowe", "country": "United Kingdom", "lat": 51.96, "lon": 1.35},
    {"port_code": "INBOM", "port_name": "Port of Nhava Sheva (Mumbai)", "country": "India", "lat": 18.95, "lon": 72.82},
    {"port_code": "INMAA", "port_name": "Port of Chennai", "country": "India", "lat": 13.08, "lon": 80.27},
    {"port_code": "JPTYO", "port_name": "Port of Tokyo", "country": "Japan", "lat": 35.68, "lon": 139.76},
    {"port_code": "AUSYD", "port_name": "Port of Sydney", "country": "Australia", "lat": -33.86, "lon": 151.20},
    {"port_code": "BRSSZ", "port_name": "Port of Santos", "country": "Brazil", "lat": -23.96, "lon": -46.33},
    {"port_code": "ZADUR", "port_name": "Port of Durban", "country": "South Africa", "lat": -29.86, "lon": 31.02},
    {"port_code": "EGPSD", "port_name": "Port Said", "country": "Egypt", "lat": 31.26, "lon": 32.30},
    {"port_code": "MYPKG", "port_name": "Port Klang", "country": "Malaysia", "lat": 3.00, "lon": 101.40},
    {"port_code": "BEZEE", "port_name": "Port of Zeebrugge", "country": "Belgium", "lat": 51.33, "lon": 3.20}
]

# Haversine distance in nautical miles
def calculate_distance(lat1, lon1, lat2, lon2):
    # Earth radius in nautical miles
    R = 3440.065
    
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    
    a = math.sin(delta_phi/2.0)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda/2.0)**2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    
    return round(R * c, 1)

def get_port_coords(port_code):
    for p in PORTS_DATA:
        if p["port_code"] == port_code:
            return p["lat"], p["lon"]
    return 0.0, 0.0

def seed_all_data(db: Session):
    # 1. Create Default Users if they don't exist
    admin_user = db.query(User).filter(User.username == "admin").first()
    if not admin_user:
        salt = bcrypt.gensalt()
        admin_user = User(
            username="admin",
            email="admin@shipops.com",
            password_hash=bcrypt.hashpw(b"admin123", salt).decode("utf-8"),
            role="Admin"
        )
        db.add(admin_user)
        
    exec_user = db.query(User).filter(User.username == "executive").first()
    if not exec_user:
        salt = bcrypt.gensalt()
        exec_user = User(
            username="executive",
            email="executive@shipops.com",
            password_hash=bcrypt.hashpw(b"exec123", salt).decode("utf-8"),
            role="Operations Executive"
        )
        db.add(exec_user)
    
    db.commit()

    # Check if we already have ports seeded
    if db.query(Port).count() > 0:
        return {"message": "Database already seeded."}

    # 2. Seed Ports
    ports_objects = []
    for p in PORTS_DATA:
        port = Port(
            port_code=p["port_code"],
            port_name=p["port_name"],
            country=p["country"]
        )
        db.add(port)
        ports_objects.append(port)
    db.commit()

    # 3. Seed 100 Customers
    company_types = ["Logistics", "Shipping", "Manufacturing", "Traders", "Enterprises", "Industries", "Group", "Solutions", "Global", "Importers"]
    first_names = ["Apex", "Pacific", "Atlantic", "Summit", "Vanguard", "Horizon", "Orion", "Titan", "Beacon", "Pinnacle", "Zenith", "Quantum", "Nexus", "Atlas", "Delta", "Echo", "Sierra", "Alpha", "Meridian", "Cascade"]
    contact_names = ["John Smith", "Jane Doe", "Michael Chang", "Sarah Jenkins", "David Patel", "Elena Rostova", "Robert Tanaka", "Carlos Gutierrez", "Aisha Bello", "Hans Mueller", "Chloe Lefevre", "William Chen", "Emily Watson", "Ahmed Al-Mansoori", "Sanjay Kumar", "Maria Silva", "Oliver Green", "Sophia Rossi", "Lars Nielsen", "Yuki Sato"]
    
    customers_objects = []
    for i in range(100):
        comp_name = f"{random.choice(first_names)} {random.choice(company_types)} {i+1}"
        cust_id = f"CUST-{1000 + i}"
        email = comp_name.lower().replace(" ", "") + "@example.com"
        
        customer = Customer(
            id=cust_id,
            company_name=comp_name,
            contact_person=random.choice(contact_names),
            email=email,
            phone=f"+1-{random.randint(100, 999)}-555-{random.randint(1000, 9999)}",
            address=f"{random.randint(1, 9999)} Shipping Way, Cargo District, Suite {random.randint(1, 100)}",
            gst_number=f"{random.randint(10, 99)}ABCDE{random.randint(1000, 9999)}F{random.randint(1, 9)}Z{random.randint(1, 9)}"
        )
        db.add(customer)
        customers_objects.append(customer)
    db.commit()

    # 4. Seed 500 Containers
    container_types = ["20GP", "40GP", "40HC", "20RF", "40RF"]
    capacities = {"20GP": 28.0, "40GP": 26.5, "40HC": 26.5, "20RF": 24.0, "40RF": 29.0}
    prefixes = ["MSCU", "CMAU", "MAEU", "HLCU", "COSU", "ONEU"]
    
    containers_objects = []
    for i in range(500):
        prefix = random.choice(prefixes)
        serial = f"{random.randint(100000, 999999)}"
        check_digit = f"{random.randint(0, 9)}"
        container_num = f"{prefix}{serial}{check_digit}"
        
        c_type = random.choice(container_types)
        cap = capacities[c_type]
        curr_loc = random.choice(PORTS_DATA)["port_code"]
        
        container = Container(
            container_number=container_num,
            container_type=c_type,
            capacity=cap,
            current_location=curr_loc,
            availability=True,
            assigned_shipment_id=None
        )
        db.add(container)
        containers_objects.append(container)
    db.commit()

    # 5. Seed 1000 Shipments
    cargo_types = ["General", "Hazardous", "Reefer", "Liquid"]
    vessels = ["Maersk Mc-Kinney Moller", "CMA CGM Marco Polo", "MSC Oscar", "OOCL Hong Kong", "HMM Algeciras", 
               "Ever Given", "ONE Apus", "COSCO Shipping Universe", "Hapag-Lloyd Hamburg Express", "MSC Gulsun"]
    
    statuses = ["Booked", "In Transit", "At Port", "Customs Clearance", "Delivered", "Delayed", "Cancelled"]
    
    # Pre-select some containers to be allocated to shipments
    # 350 shipments will be active/in transit/delivered and need assigned containers
    # The rest can be booked/cancelled without containers or container assigned
    
    base_date = datetime.now() - timedelta(days=60) # Generate history starting 60 days ago
    
    for i in range(1000):
        shipment_id = f"SH-{10001 + i}"
        booking_number = f"BKN{random.randint(10000000, 99999999)}"
        
        cust = random.choice(customers_objects)
        origin = random.choice(ports_objects)
        
        # Ensure destination is different from origin
        destination = random.choice(ports_objects)
        while destination.port_code == origin.port_code:
            destination = random.choice(ports_objects)
            
        lat1, lon1 = get_port_coords(origin.port_code)
        lat2, lon2 = get_port_coords(destination.port_code)
        dist = calculate_distance(lat1, lon1, lat2, lon2)
        
        # Calculate transit time based on distance (assuming vessel average speed of 18 knots)
        # speed = 18 knots (nautical miles per hour)
        # hours = distance / 18
        transit_days = max(2, int((dist / 18) / 24))
        
        # Randomize ETD
        etd = base_date + timedelta(days=random.randint(0, 80), hours=random.randint(0, 23))
        eta = etd + timedelta(days=transit_days, hours=random.randint(-12, 36)) # some ETA variation
        
        cargo = random.choice(cargo_types)
        weight = round(random.uniform(5.0, 28.0), 2)
        
        # Decide status based on timeline relative to current datetime
        now = datetime.now()
        if etd > now:
            status = random.choice(["Booked", "Cancelled"]) if random.random() < 0.1 else "Booked"
        elif eta > now:
            status = random.choice(["In Transit", "At Port", "Customs Clearance", "Delayed"])
        else:
            status = random.choice(["Delivered", "Delayed"]) if random.random() < 0.9 else "Cancelled"
            
        # Pricing based on cargo type and distance
        base_rate = 1.5 * dist # $1.5 per mile
        cargo_multipliers = {"General": 1.0, "Hazardous": 1.5, "Reefer": 1.3, "Liquid": 1.2}
        charges = round(base_rate * cargo_multipliers[cargo] + random.uniform(200, 500), 2)
        
        container_num = None
        # Assign a container for In Transit, At Port, Customs Clearance, Delivered, Delayed
        if status in ["In Transit", "At Port", "Customs Clearance", "Delivered", "Delayed"]:
            # Find an available container of suitable type
            suitable_type = "40RF" if cargo == "Reefer" else random.choice(["20GP", "40GP", "40HC"])
            
            # Filter available container in memory to keep it fast
            matched_containers = [c for c in containers_objects if c.availability and (c.container_type == suitable_type or c.container_type == "40GP")]
            if matched_containers:
                container = matched_containers[0]
                container_num = container.container_number
                
                # Update container status
                container.availability = False
                container.assigned_shipment_id = shipment_id
                
                # If delivered, free the container and change its location to destination port
                if status == "Delivered":
                    container.availability = True
                    container.assigned_shipment_id = None
                    container.current_location = destination.port_code
                elif status in ["In Transit", "At Port", "Customs Clearance", "Delayed"]:
                    # Location is either origin, destination or middle
                    container.current_location = origin.port_code if status in ["At Port", "Customs Clearance"] else destination.port_code
        
        shipment = Shipment(
            shipment_id=shipment_id,
            booking_number=booking_number,
            customer_id=cust.id,
            origin_port_code=origin.port_code,
            destination_port_code=destination.port_code,
            cargo_type=cargo,
            weight=weight,
            container_number=container_num,
            etd=etd,
            eta=eta,
            vessel_name=random.choice(vessels),
            status=status,
            freight_charges=charges,
            created_at=etd - timedelta(days=random.randint(1, 5)) # booked 1-5 days before etd
        )
        db.add(shipment)
        
    db.commit()
    
    # 6. Add some system audit logs
    system_log = AuditLog(
        timestamp=datetime.now(),
        user_id=None,
        username="System",
        action="Database Seeded",
        module="System",
        details="Automatically generated 100 Customers, 20 Ports, 500 Containers, and 1000 Shipments for testing."
    )
    db.add(system_log)
    db.commit()
    
    return {"message": "Database successfully seeded with realistic dummy maritime logistics data."}
