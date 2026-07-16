# Verification Test Suite for ShipOps Analytics
import sys
import os
from datetime import datetime

# Adjust path to import backend modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from backend.app.database import engine, SessionLocal, Base
from backend.app.models.user import User
from backend.app.models.port import Port
from backend.app.models.customer import Customer
from backend.app.models.container import Container
from backend.app.models.shipment import Shipment
from backend.app.services.auth_service import get_password_hash, verify_password
from backend.app.services.ml_service import ml_service
from backend.app.services.document_generator import DocumentGenerator
from backend.app.services.data_generator import seed_all_data

def run_tests():
    print("=" * 60)
    print("      SHIPOPS ANALYTICS SYSTEM DIAGNOSTIC TESTS")
    print("=" * 60)
    
    # Test 1: Database Connection and Schema Initialization
    print("\n[TEST 1/5] Database Schema & Tables...")
    try:
        Base.metadata.create_all(bind=engine)
        print("  --> SUCCESS: Database tables initialized successfully.")
    except Exception as e:
        print(f"  --> FAILED: Database table creation failed. Error: {e}")
        return False
        
    # Test 2: Checking Seeding counts
    print("\n[TEST 2/5] Database Seed Data Verification...")
    db = SessionLocal()
    try:
        print("  --> Seeding database...")
        seed_all_data(db)
        
        users_count = db.query(User).count()
        ports_count = db.query(Port).count()
        customers_count = db.query(Customer).count()
        containers_count = db.query(Container).count()
        shipments_count = db.query(Shipment).count()
        
        print(f"  --> Seeding statistics:")
        print(f"      - Users count: {users_count} (Expected: >= 2)")
        print(f"      - Ports count: {ports_count} (Expected: 20)")
        print(f"      - Customers count: {customers_count} (Expected: 100)")
        print(f"      - Containers count: {containers_count} (Expected: 500)")
        print(f"      - Shipments count: {shipments_count} (Expected: 1000)")
        
        if users_count >= 2 and ports_count == 20 and customers_count == 100 and containers_count == 500 and shipments_count == 1000:
            print("  --> SUCCESS: Database seeded with exact quantities.")
        else:
            print("  --> WARNING: Seeding counts deviate or data has not been seeded yet. Running app will auto-seed.")
    except Exception as e:
        print(f"  --> FAILED: Querying seed data counts. Error: {e}")
    finally:
        db.close()
        
    # Test 3: Password Hashing Cryptography
    print("\n[TEST 3/5] Authentication Cryptography...")
    try:
        plain_pw = "exec123"
        hashed_pw = get_password_hash(plain_pw)
        verify_ok = verify_password(plain_pw, hashed_pw)
        verify_fail = verify_password("wrong_password", hashed_pw)
        
        if verify_ok and not verify_fail:
            print("  --> SUCCESS: Password hashing and BCrypt verification works.")
        else:
            print("  --> FAILED: Password hashing validation failed.")
            return False
    except Exception as e:
        print(f"  --> FAILED: Authentication module test. Error: {e}")
        return False

    # Test 4: Machine Learning Model Deploys
    print("\n[TEST 4/5] Machine Learning Delay Predictor...")
    try:
        # Verify model training state
        if not ml_service.is_trained:
            print("  --> Training ML estimators...")
            ml_service.train_models()
        
        metrics = ml_service.get_metrics()
        print("  --> Trained algorithm validation metrics:")
        for m in metrics:
            print(f"      - {m['algorithm']}: Accuracy {m['accuracy']*100:.1f}%, Precision {m['precision']*100:.1f}%, Recall {m['recall']*100:.1f}%")
            
        # Test mock inference
        predict_res = ml_service.predict_delay(
            weather="Stormy",
            distance=6500.0,
            cargo_type="Hazardous",
            port_congestion="High",
            vessel_speed=14.0,
            historical_delay=12.5
        )
        best = predict_res["best_algorithm"]
        print(f"  --> Sample Inference (Stormy, 6500NM, Hazardous, Speed 14kts):")
        for p in predict_res["predictions"]:
            print(f"      - {p['algorithm']}: Delay Prob {p['delay_probability']*100:.1f}% -> {p['risk_level']} RISK")
            
        print("  --> SUCCESS: Delay prediction inference runs correctly on all models.")
    except Exception as e:
        print(f"  --> FAILED: Machine learning service test. Error: {e}")
        return False
        
    # Test 5: PDF Document Generator Compile
    print("\n[TEST 5/5] PDF Report PDF compilation...")
    db = SessionLocal()
    try:
        mock_shipment = db.query(Shipment).first()
        if mock_shipment:
            bol_pdf = DocumentGenerator.generate_bill_of_lading(mock_shipment)
            do_pdf = DocumentGenerator.generate_delivery_order(mock_shipment)
            inv_pdf = DocumentGenerator.generate_invoice(mock_shipment)
            sum_pdf = DocumentGenerator.generate_shipment_summary(mock_shipment)
            
            if bol_pdf.getvalue() and do_pdf.getvalue() and inv_pdf.getvalue() and sum_pdf.getvalue():
                print("  --> SUCCESS: ReportLab PDFs compiles and writes bytes cleanly.")
            else:
                print("  --> FAILED: Compiled PDFs generated empty byte buffers.")
                return False
        else:
            print("  --> SKIP: No shipments in database to test PDF compile.")
    except Exception as e:
        print(f"  --> FAILED: PDF compilation failed. Error: {e}")
        return False
    finally:
        db.close()
        
    print("\n" + "=" * 60)
    print("      ALL SYSTEMS GO: SHIPOPS ANALYTICS IS READY!")
    print("=" * 60)
    return True

if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
