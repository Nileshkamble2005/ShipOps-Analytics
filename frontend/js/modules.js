// Operations and CRUD Modules for ShipOps Analytics

// 1. CUSTOMERS MANAGEMENT
async function loadCustomersData(searchQuery = "") {
    try {
        const query = searchQuery ? `?search=${encodeURIComponent(searchQuery)}` : "";
        const data = await apiFetch(`/customers${query}`);
        
        const tbody = document.getElementById("customers-table-body");
        if (!tbody) return;
        
        tbody.innerHTML = "";
        data.forEach(cust => {
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td><b>${cust.id}</b></td>
                <td>${cust.company_name}</td>
                <td>${cust.contact_person}</td>
                <td>${cust.email}</td>
                <td>${cust.phone}</td>
                <td>${cust.gst_number}</td>
                <td>
                    <div class="d-flex gap-2">
                        <button class="btn btn-sm btn-outline-primary btn-action admin-only" onclick="openEditCustomerModal('${cust.id}')"><i class="fa-solid fa-pen"></i></button>
                        <button class="btn btn-sm btn-outline-danger btn-action admin-only" onclick="handleDeleteCustomer('${cust.id}')"><i class="fa-solid fa-trash"></i></button>
                    </div>
                </td>
            `;
            tbody.appendChild(tr);
        });
        
        // Hide admin actions if user is executive
        applyRoleRestrictions();
    } catch (err) {
        showToast("Failed to load customers: " + err.message, "error");
    }
}

function openAddCustomerModal() {
    document.getElementById("customer-form-title").innerText = "Add New Customer";
    document.getElementById("customer-id-input").value = "";
    document.getElementById("customer-form").reset();
    
    const modal = new bootstrap.Modal(document.getElementById("customer-modal"));
    modal.show();
}

async function openEditCustomerModal(id) {
    try {
        const cust = await apiFetch(`/customers/${id}`);
        
        document.getElementById("customer-form-title").innerText = "Edit Customer Details";
        document.getElementById("customer-id-input").value = cust.id;
        document.getElementById("cust-company-name").value = cust.company_name;
        document.getElementById("cust-contact-person").value = cust.contact_person;
        document.getElementById("cust-email").value = cust.email;
        document.getElementById("cust-phone").value = cust.phone;
        document.getElementById("cust-gst").value = cust.gst_number;
        document.getElementById("cust-address").value = cust.address;
        
        const modal = new bootstrap.Modal(document.getElementById("customer-modal"));
        modal.show();
    } catch (err) {
        showToast("Failed to load customer: " + err.message, "error");
    }
}

async function submitCustomerForm() {
    const id = document.getElementById("customer-id-input").value;
    const body = {
        company_name: document.getElementById("cust-company-name").value,
        contact_person: document.getElementById("cust-contact-person").value,
        email: document.getElementById("cust-email").value,
        phone: document.getElementById("cust-phone").value,
        gst_number: document.getElementById("cust-gst").value,
        address: document.getElementById("cust-address").value,
    };
    
    try {
        if (id) { // Update
            await apiFetch(`/customers/${id}`, {
                method: "PUT",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(body)
            });
            showToast("Customer updated successfully.", "success");
        } else { // Create
            await apiFetch("/customers", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(body)
            });
            showToast("Customer created successfully.", "success");
        }
        
        // Hide modal and refresh list
        bootstrap.Modal.getInstance(document.getElementById("customer-modal")).hide();
        loadCustomersData();
    } catch (err) {
        showToast("Operation failed: " + err.message, "error");
    }
}

async function handleDeleteCustomer(id) {
    if (!confirm(`Are you sure you want to delete customer '${id}'?`)) return;
    try {
        await apiFetch(`/customers/${id}`, { method: "DELETE" });
        showToast("Customer deleted successfully.", "success");
        loadCustomersData();
    } catch (err) {
        showToast("Deletion failed: " + err.message, "error");
    }
}

// 2. CONTAINER MANAGEMENT
async function loadContainersData(searchQuery = "") {
    try {
        const query = searchQuery ? `?search=${encodeURIComponent(searchQuery)}` : "";
        const data = await apiFetch(`/containers${query}`);
        
        const tbody = document.getElementById("containers-table-body");
        if (!tbody) return;
        
        tbody.innerHTML = "";
        data.forEach(c => {
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td><b>${c.container_number}</b></td>
                <td>${c.container_type}</td>
                <td>${c.capacity} MT</td>
                <td>${c.current_location}</td>
                <td>
                    <span class="badge ${c.availability ? 'bg-success' : 'bg-secondary'}">
                        ${c.availability ? 'Available' : 'Assigned'}
                    </span>
                </td>
                <td>${c.assigned_shipment_id || '-'}</td>
                <td>
                    <button class="btn btn-sm btn-outline-danger btn-action admin-only" onclick="handleDeleteContainer('${c.container_number}')"><i class="fa-solid fa-trash"></i></button>
                </td>
            `;
            tbody.appendChild(tr);
        });
        applyRoleRestrictions();
    } catch (err) {
        showToast("Failed to load containers: " + err.message, "error");
    }
}

function openAddContainerModal() {
    loadPortsDropdown("container-location-select");
    const modal = new bootstrap.Modal(document.getElementById("container-modal"));
    modal.show();
}

async function submitContainerForm() {
    const body = {
        container_number: document.getElementById("cont-number").value,
        container_type: document.getElementById("cont-type").value,
        capacity: parseFloat(document.getElementById("cont-capacity").value),
        current_location: document.getElementById("container-location-select").value,
        availability: true
    };
    
    try {
        await apiFetch("/containers", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(body)
        });
        showToast("Container added successfully.", "success");
        bootstrap.Modal.getInstance(document.getElementById("container-modal")).hide();
        loadContainersData();
    } catch (err) {
        showToast("Add failed: " + err.message, "error");
    }
}

async function handleBulkUploadContainers(event) {
    event.preventDefault();
    const fileInput = document.getElementById("containers-file-input");
    if (fileInput.files.length === 0) {
        showToast("Please select a file to upload.", "warning");
        return;
    }
    
    const formData = new FormData();
    formData.append("file", fileInput.files[0]);
    
    const token = localStorage.getItem("access_token");
    
    try {
        const response = await fetch("/api/containers/upload", {
            method: "POST",
            headers: { "Authorization": `Bearer ${token}` },
            body: formData
        });
        
        const data = await response.json();
        if (response.ok) {
            showToast(`Bulk upload done! Success: ${data.success_count}, Failed: ${data.failed_count}`, "success");
            if (data.errors && data.errors.length > 0) {
                console.warn("Upload Warnings:", data.errors);
                alert("Upload completed with warnings:\n" + data.errors.slice(0, 5).join("\n"));
            }
            loadContainersData();
            fileInput.value = "";
        } else {
            showToast(data.detail || "Spreadsheet upload failed", "error");
        }
    } catch (err) {
        showToast("Upload failed: " + err.message, "error");
    }
}

async function handleDeleteContainer(number) {
    if (!confirm(`Are you sure you want to delete container '${number}'?`)) return;
    try {
        await apiFetch(`/containers/${number}`, { method: "DELETE" });
        showToast("Container deleted successfully.", "success");
        loadContainersData();
    } catch (err) {
        showToast("Deletion failed: " + err.message, "error");
    }
}

// 3. SHIPMENT MANAGEMENT
async function loadShipmentsData(filterStatus = "", searchQuery = "") {
    try {
        let params = [];
        if (filterStatus) params.push(`status=${encodeURIComponent(filterStatus)}`);
        if (searchQuery) params.push(`search=${encodeURIComponent(searchQuery)}`);
        
        const query = params.length > 0 ? `?${params.join("&")}` : "";
        const data = await apiFetch(`/shipments${query}`);
        
        const tbody = document.getElementById("shipments-table-body");
        if (!tbody) return;
        
        tbody.innerHTML = "";
        data.forEach(s => {
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td><b>${s.shipment_id}</b></td>
                <td>${s.booking_number}</td>
                <td>${s.customer_name}</td>
                <td>${s.origin_port_code} &rarr; ${s.destination_port_code}</td>
                <td>${s.vessel_name}</td>
                <td><span class="badge-status badge-${s.status.toLowerCase().replace(" ", "")}">${s.status}</span></td>
                <td>${formatCurrency(s.freight_charges)}</td>
                <td>
                    <div class="dropdown">
                        <button class="btn btn-sm btn-outline-secondary dropdown-toggle" type="button" data-bs-toggle="dropdown">
                            Actions
                        </button>
                        <ul class="dropdown-menu">
                            <li><a class="dropdown-item" href="#" onclick="openEditShipmentModal('${s.shipment_id}')"><i class="fa-solid fa-pen me-2"></i>Edit / Assign</a></li>
                            <li><a class="dropdown-item" href="#" onclick="triggerTracking('${s.shipment_id}')"><i class="fa-solid fa-location-crosshairs me-2"></i>Track Voyage</a></li>
                            <li><hr class="dropdown-header">Export Documents</li>
                            <li><a class="dropdown-item" href="#" onclick="downloadPDF('/reports/bill-of-lading/${s.shipment_id}', 'BillOfLading_${s.booking_number}.pdf')"><i class="fa-solid fa-file-pdf text-danger me-2"></i>Bill of Lading</a></li>
                            <li><a class="dropdown-item" href="#" onclick="downloadPDF('/reports/delivery-order/${s.shipment_id}', 'DeliveryOrder_${s.booking_number}.pdf')"><i class="fa-solid fa-file-pdf text-info me-2"></i>Delivery Order</a></li>
                            <li><a class="dropdown-item" href="#" onclick="downloadPDF('/reports/invoice/${s.shipment_id}', 'Invoice_${s.booking_number}.pdf')"><i class="fa-solid fa-file-pdf text-success me-2"></i>Shipping Invoice</a></li>
                            <li><a class="dropdown-item" href="#" onclick="downloadPDF('/reports/summary/${s.shipment_id}', 'ShipmentSummary_${s.shipment_id}.pdf')"><i class="fa-solid fa-file-pdf text-primary me-2"></i>Shipment Summary</a></li>
                            <li class="admin-only"><hr class="dropdown-divider"></li>
                            <li class="admin-only"><a class="dropdown-item text-danger" href="#" onclick="handleCancelShipment('${s.shipment_id}')"><i class="fa-solid fa-circle-xmark me-2"></i>Cancel Shipment</a></li>
                        </ul>
                    </div>
                </td>
            `;
            tbody.appendChild(tr);
        });
        applyRoleRestrictions();
    } catch (err) {
        showToast("Failed to load shipments: " + err.message, "error");
    }
}

async function openAddShipmentModal() {
    // Load lists for dropdowns
    await loadCustomersDropdown("ship-customer-select");
    await loadPortsDropdown("ship-origin-select");
    await loadPortsDropdown("ship-dest-select");
    await loadAvailableContainersDropdown("ship-container-select");
    
    document.getElementById("shipment-form-title").innerText = "Create Shipment Booking";
    document.getElementById("shipment-id-input").value = "";
    document.getElementById("shipment-form").reset();
    
    const modal = new bootstrap.Modal(document.getElementById("shipment-modal"));
    modal.show();
}

async function openEditShipmentModal(id) {
    try {
        const s = await apiFetch(`/shipments/${id}`);
        
        await loadCustomersDropdown("ship-customer-select");
        await loadPortsDropdown("ship-origin-select");
        await loadPortsDropdown("ship-dest-select");
        // Pass currently assigned container to include it in the options
        await loadAvailableContainersDropdown("ship-container-select", s.container_number);
        
        document.getElementById("shipment-form-title").innerText = `Update Shipment ${s.shipment_id}`;
        document.getElementById("shipment-id-input").value = s.shipment_id;
        document.getElementById("ship-booking-no").value = s.booking_number;
        document.getElementById("ship-customer-select").value = s.customer_id;
        document.getElementById("ship-origin-select").value = s.origin_port_code;
        document.getElementById("ship-dest-select").value = s.destination_port_code;
        document.getElementById("ship-cargo-type").value = s.cargo_type;
        document.getElementById("ship-weight").value = s.weight;
        document.getElementById("ship-container-select").value = s.container_number || "";
        document.getElementById("ship-etd").value = s.etd.substring(0, 16);
        document.getElementById("ship-eta").value = s.eta.substring(0, 16);
        document.getElementById("ship-vessel").value = s.vessel_name;
        document.getElementById("ship-status").value = s.status;
        document.getElementById("ship-charges").value = s.freight_charges;
        
        const modal = new bootstrap.Modal(document.getElementById("shipment-modal"));
        modal.show();
    } catch (err) {
        showToast("Failed to load shipment: " + err.message, "error");
    }
}

async function submitShipmentForm() {
    const id = document.getElementById("shipment-id-input").value;
    const body = {
        booking_number: document.getElementById("ship-booking-no").value,
        customer_id: document.getElementById("ship-customer-select").value,
        origin_port_code: document.getElementById("ship-origin-select").value,
        destination_port_code: document.getElementById("ship-dest-select").value,
        cargo_type: document.getElementById("ship-cargo-type").value,
        weight: parseFloat(document.getElementById("ship-weight").value),
        container_number: document.getElementById("ship-container-select").value || null,
        etd: document.getElementById("ship-etd").value,
        eta: document.getElementById("ship-eta").value,
        vessel_name: document.getElementById("ship-vessel").value,
        status: document.getElementById("ship-status").value,
        freight_charges: parseFloat(document.getElementById("ship-charges").value)
    };
    
    try {
        if (id) {
            await apiFetch(`/shipments/${id}`, {
                method: "PUT",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(body)
            });
            showToast("Shipment updated successfully.", "success");
        } else {
            await apiFetch("/shipments", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(body)
            });
            showToast("Shipment booked successfully.", "success");
        }
        bootstrap.Modal.getInstance(document.getElementById("shipment-modal")).hide();
        loadShipmentsData();
    } catch (err) {
        showToast("Booking failed: " + err.message, "error");
    }
}

async function handleCancelShipment(id) {
    if (!confirm(`Are you sure you want to cancel shipment booking '${id}'? This will release the container.`)) return;
    try {
        await apiFetch(`/shipments/${id}`, { method: "DELETE" });
        showToast("Shipment cancelled and container released.", "info");
        loadShipmentsData();
    } catch (err) {
        showToast("Operation failed: " + err.message, "error");
    }
}

// 4. PORTS MANAGEMENT
async function loadPortsData() {
    try {
        const data = await apiFetch("/ports");
        const tbody = document.getElementById("ports-table-body");
        if (!tbody) return;
        
        tbody.innerHTML = "";
        data.forEach(p => {
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td><b>${p.port_code}</b></td>
                <td>${p.port_name}</td>
                <td>${p.country}</td>
            `;
            tbody.appendChild(tr);
        });
    } catch (err) {
        showToast("Failed to load ports list: " + err.message, "error");
    }
}

// DROPDOWN LOAD HELPERS
async function loadCustomersDropdown(elementId) {
    const select = document.getElementById(elementId);
    if (!select) return;
    try {
        const data = await apiFetch("/customers");
        select.innerHTML = '<option value="">-- Select Customer --</option>';
        data.forEach(c => {
            select.innerHTML += `<option value="${c.id}">${c.company_name} (${c.id})</option>`;
        });
    } catch (err) {
        console.error("Dropdown error:", err);
    }
}

async function loadPortsDropdown(elementId) {
    const select = document.getElementById(elementId);
    if (!select) return;
    try {
        const data = await apiFetch("/ports");
        select.innerHTML = '<option value="">-- Select Port --</option>';
        data.forEach(p => {
            select.innerHTML += `<option value="${p.port_code}">${p.port_name} (${p.port_code})</option>`;
        });
    } catch (err) {
        console.error("Dropdown error:", err);
    }
}

async function loadAvailableContainersDropdown(elementId, currentAssigned = null) {
    const select = document.getElementById(elementId);
    if (!select) return;
    try {
        const data = await apiFetch("/containers?available_only=true");
        select.innerHTML = '<option value="">-- No Container (TBA) --</option>';
        
        // If there's currently an assigned container, include it as the first option
        if (currentAssigned) {
            select.innerHTML += `<option value="${currentAssigned}" selected>${currentAssigned} (Currently Assigned)</option>`;
        }
        
        data.forEach(c => {
            // Avoid duplicates
            if (c.container_number !== currentAssigned) {
                select.innerHTML += `<option value="${c.container_number}">${c.container_number} [${c.container_type} - Cap: ${c.capacity} MT]</option>`;
            }
        });
    } catch (err) {
        console.error("Dropdown error:", err);
    }
}

// DOCUMENT EXPORTS HELPERS
async function downloadPDF(endpoint, filename) {
    try {
        const response = await apiFetch(endpoint);
        triggerFileDownload(response, filename);
        showToast("PDF document downloaded.", "success");
    } catch (err) {
        showToast("Failed to download document: " + err.message, "error");
    }
}

// Quick trigger tracking from shipment row click
function triggerTracking(shipmentId) {
    navigateTo("tracking");
    document.getElementById("tracking-query-input").value = shipmentId;
    handleTrackShipment(shipmentId);
}

function applyRoleRestrictions() {
    const role = localStorage.getItem("role");
    const adminElements = document.querySelectorAll(".admin-only");
    if (role === "Admin") {
        adminElements.forEach(el => el.classList.remove("d-none"));
    } else {
        adminElements.forEach(el => el.classList.add("d-none"));
    }
}
