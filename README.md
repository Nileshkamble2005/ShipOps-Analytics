# ShipOps Analytics
### Smart Maritime Operations & Analytics Platform

ShipOps Analytics is an enterprise-grade, full-stack maritime logistics and NVOCC operations dashboard. Built with a robust **FastAPI backend** (incorporating SQLAlchemy ORM and PostgreSQL), a sleek **Bootstrap 5 responsive frontend**, and integrated **Scikit-Learn Machine Learning models**, it helps operations teams manage cargo shipments, allocate containers, track voyages via an interactive Leaflet.js map, and predict shipping delays.

---

## 🚀 Quick Start Guide

### Prerequisites
- **Python 3.12+**
- **PostgreSQL** (running locally on port 5432) OR fallback to **SQLite** (automatic fallback is built-in).

### 1. Installation
Clone or navigate to the project directory and create a virtual environment:
```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment
# On Windows:
.venv\Scripts\activate
# On macOS/Linux:
source .venv/bin/activate

# Install required dependencies
pip install -r requirements.txt
```

### 2. Configure Environment Variables
Copy `.env.example` to `.env` and adjust database credentials if needed:
```bash
cp .env.example .env
```
Default connection string:
- `DATABASE_URL=postgresql://postgres:postgres@localhost:5432/shipops_db`

### 3. Run Diagnostic Verification
Verify that database tables generate, mock datasets seed, password cryptography works, and the ML algorithms train successfully:
```bash
python backend/tests/run_tests.py
```

### 4. Start the Application
Run the Uvicorn web server to serve the API and the static frontend:
```bash
python -m uvicorn backend.app.main:app --reload
```
Open **[http://localhost:8000](http://localhost:8000)** in your web browser.

---

## 🔑 Demonstration Credentials
Log in with either role to view customized UI views:

| Role | Username | Password | Actions Allowed |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin` | `admin123` | Full dashboard KPIs, CRUD Customers, Containers, Ports, Employee management, System Audit Logs, PDF/Excel reports download. |
| **Operations Executive** | `executive` | `exec123` | View KPIs, Book Shipments, Update statuses, Assign containers, Track shipments, View AI predictors, and generate Bill of Ladings / Invoices. |

---

## 📊 Database Schema & Relationships (ER Diagram)

The database schema is fully normalized in PostgreSQL. Below is the Entity-Relationship Diagram represented in Mermaid:

```mermaid
erDiagram
    users {
        int id PK
        varchar username UK
        varchar email UK
        varchar password_hash
        varchar role
        timestamp created_at
    }
    customers {
        varchar id PK "Format: CUST-XXXX"
        varchar company_name UK
        varchar contact_person
        varchar email UK
        varchar phone
        text address
        varchar gst_number
    }
    ports {
        varchar port_code PK "LOCODE e.g. USLAX"
        varchar port_name
        varchar country
    }
    containers {
        varchar container_number PK "BIC e.g. MSCU1234567"
        varchar container_type "e.g. 20GP, 40RF"
        numeric capacity "MT"
        varchar current_location FK "points to ports.port_code"
        boolean availability
        varchar assigned_shipment_id "Loose reference"
    }
    shipments {
        varchar shipment_id PK "Format: SH-10001"
        varchar booking_number UK "Format: BKNXXXXXXXX"
        varchar customer_id FK "points to customers.id"
        varchar origin_port_code FK "points to ports.port_code"
        varchar destination_port_code FK "points to ports.port_code"
        varchar cargo_type
        numeric weight
        varchar container_number FK "points to containers.container_number"
        timestamp etd
        timestamp eta
        varchar vessel_name
        varchar status
        numeric freight_charges
        timestamp created_at
    }
    audit_logs {
        int id PK
        timestamp timestamp
        int user_id FK
        varchar username
        varchar action
        varchar module
        text details
    }

    customers ||--o{ shipments : places
    ports ||--o{ shipments : "origin port"
    ports ||--o{ shipments : "destination port"
    ports ||--o{ containers : houses
    containers ||--o| shipments : "allocated to"
    users ||--o{ audit_logs : performs
```

---

## ⚡ Core Application Modules

### 1. Operations KPI Dashboard
- **Animated Cards**: Counts Total, Active, Delivered, and Delayed shipments, container availability, active customers, and revenue totals.
- **Interactive Visualizations (Chart.js)**:
  1. *Monthly Shipment Vol*: Bar and line combo chart.
  2. *Revenue Trend*: Time-series line chart.
  3. *Shipment Status*: 7-color status distribution doughnut chart.
  4. *Port Traffic*: Horizontal bar chart highlighting busy loading ports.
  5. *Top Customers*: Polar Area distribution.
  6. *Delay Factor Analysis*: Radar chart evaluating weather vs. congestion.
  7. *Weekly Shipment Volume*: Last 8 weeks trend line.

### 2. Real-time Tracking & Leaflet Map
- **Inter-port Routing**: Draws dotted route polylines between loading and discharge ports using actual UN/LOCODE geographical coordinates.
- **Transit Progression**: Computes elapsed time relative to ETD/ETA and animates a container cargo ship icon moving along the path.
- **Deep-linking & QR Codes**: Generates a dynamic QR code pointing to `/?track=SH-XXXXX`. Scanning the code or launching the URL with query parameters loads the tracking view instantly on mobile devices.

### 3. AI Predictive Delay Module
- Deploys **Random Forest**, **Decision Tree**, and **Logistic Regression** classifiers trained on historical voyage datasets.
- Predicts probability of arrival delays based on:
  - *Weather Conditions*: Sunny, Rainy, Foggy, Stormy.
  - *Distance*: Nautical miles.
  - *Cargo Category*: General, Liquid, Reefer, Hazardous.
  - *Port Congestion*: Low, Medium, High.
  - *Vessel Speed*: knots.
  - *Historical Delay*: Hours.
- Generates **operational advice** (e.g. recommend a speed increase of +1.5 knots or shifting bunkering schedules).
- Plots **Validation Metrics Comparison Chart** (Accuracy, Precision, Recall) for side-by-side assessment of models.

### 4. Excel & PDF Reports Export
- **PDF Documents (ReportLab)**:
  - *Bill of Lading*: Official layout with exporter details, port specifications, cargo list, and signature blocks.
  - *Delivery Order*: Release instructions for terminal gates.
  - *Shipping Invoice*: Charge list (Ocean Freight, Documentation, Handling) with GST 18% calculation.
  - *Shipment Summary*: Executive single-page printable record.
- **Excel Reports (OpenPyXL)**: Exports Revenue, Delay, Daily, Weekly, and Monthly reports with styled headers, custom column widths, and correct data formats.
- **Excel Bulk Import**: Upload spreadsheet files to register or update container fleets in bulk.

---

## 🔒 Security & Data Integrity
- **JWT Session Timeout**: Tokens expire after 120 minutes. Sets HTTP-only cookies to secure sessions against XSS.
- **Password Cryptography**: Native `bcrypt` library hashes passwords with salt, fully compatible with Python 3.12.
- **Input Validation**: Pydantic schemas enforce type safety and email validation before committing database writes.
- **Audit Logging**: Saves all user-initiated modifications (creates, updates, deletes) in a centralized system log table.

---

## 🎨 Theme & Sidebar Customizations
- **Sidebar Layout**: Flex layout binds "Back to Home" and "Sign Out" to the **bottom-left corner** of the screen for unified operation controls.
- **Login & Registration Navigation**: Added "Back to Home" options on both the login and registration cards to let operators easily return to the public landing page.
- **Instant Map Visibility**: Optimized Leaflet resize recalculations, reducing map visibility latency to 10ms upon switching tabs for a responsive experience.
- **Premium Dark Mode Visibility**: Integrated dark-theme CSS overrides for Bootstrap elements (tables, modals, forms, and dropdowns) ensuring 100% text readability and contrast in dark mode.
