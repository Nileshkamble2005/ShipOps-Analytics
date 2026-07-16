// Main Application Controller for ShipOps Analytics

document.addEventListener("DOMContentLoaded", () => {
    // 1. Initialize Auth Check
    checkAuthState();
    
    // 2. Set up Nav Link Clicks
    const navLinks = document.querySelectorAll(".sidebar .nav-link");
    navLinks.forEach(link => {
        link.addEventListener("click", (e) => {
            e.preventDefault();
            const viewName = link.getAttribute("href").substring(1);
            navigateTo(viewName);
        });
    });

    // 2b. Bind Home Page buttons
    const btnEnter = document.getElementById("btn-enter-terminal");
    if (btnEnter) {
        btnEnter.addEventListener("click", (e) => {
            e.preventDefault();
            showLoginView();
        });
    }
    const btnEnterNav = document.getElementById("btn-enter-terminal-nav");
    if (btnEnterNav) {
        btnEnterNav.addEventListener("click", (e) => {
            e.preventDefault();
            showLoginView();
        });
    }
    const btnBackHome = document.getElementById("btn-back-home");
    if (btnBackHome) {
        btnBackHome.addEventListener("click", (e) => {
            e.preventDefault();
            showHomeView();
        });
    }
    const btnLoginBackHome = document.getElementById("btn-login-back-home");
    if (btnLoginBackHome) {
        btnLoginBackHome.addEventListener("click", (e) => {
            e.preventDefault();
            showHomeView();
        });
    }
    const btnRegisterBackHome = document.getElementById("btn-register-back-home");
    if (btnRegisterBackHome) {
        btnRegisterBackHome.addEventListener("click", (e) => {
            e.preventDefault();
            showHomeView();
        });
    }
    const landingTrackForm = document.getElementById("landing-track-form");
    if (landingTrackForm) {
        landingTrackForm.addEventListener("submit", (e) => {
            e.preventDefault();
            const val = document.getElementById("landing-track-input").value.trim();
            if (val) {
                const token = localStorage.getItem("access_token");
                if (token) {
                    initAppSession();
                    navigateTo("tracking");
                    document.getElementById("tracking-query-input").value = val;
                    handleTrackShipment(val);
                } else {
                    showToast("Please sign in to access secure real-time tracking data.", "info");
                    showLoginView();
                    localStorage.setItem("pending_track_query", val);
                }
            }
        });
    }
    
    // 3. Bind Auth Forms
    const loginForm = document.getElementById("login-form");
    if (loginForm) {
        loginForm.addEventListener("submit", (e) => {
            e.preventDefault();
            const u = document.getElementById("login-username").value;
            const p = document.getElementById("login-password").value;
            handleLogin(u, p);
        });
    }
    
    const registerForm = document.getElementById("register-form");
    if (registerForm) {
        registerForm.addEventListener("submit", (e) => {
            e.preventDefault();
            const u = document.getElementById("reg-username").value;
            const em = document.getElementById("reg-email").value;
            const p = document.getElementById("reg-password").value;
            const r = document.getElementById("reg-role").value;
            handleRegister(u, em, p, r);
        });
    }
    
    // 4. Bind Search Bars
    const custSearch = document.getElementById("cust-search-input");
    if (custSearch) {
        custSearch.addEventListener("input", (e) => {
            loadCustomersData(e.target.value);
        });
    }
    
    const contSearch = document.getElementById("cont-search-input");
    if (contSearch) {
        contSearch.addEventListener("input", (e) => {
            loadContainersData(e.target.value);
        });
    }
    
    const shipSearch = document.getElementById("ship-search-input");
    const shipStatusFilter = document.getElementById("ship-status-filter");
    
    const triggerShipmentReload = () => {
        const sVal = shipSearch ? shipSearch.value : "";
        const fVal = shipStatusFilter ? shipStatusFilter.value : "";
        loadShipmentsData(fVal, sVal);
    };
    
    if (shipSearch) shipSearch.addEventListener("input", triggerShipmentReload);
    if (shipStatusFilter) shipStatusFilter.addEventListener("change", triggerShipmentReload);
    
    // 5. Global Search in Top Nav
    const globalSearch = document.getElementById("top-global-search");
    if (globalSearch) {
        globalSearch.addEventListener("submit", (e) => {
            e.preventDefault();
            const q = document.getElementById("global-search-input").value.trim();
            if (q) {
                // Determine if it looks like customer ID, shipment, container, etc.
                const val = q.toUpperCase();
                if (val.startsWith("CUST-")) {
                    navigateTo("customers");
                    document.getElementById("cust-search-input").value = q;
                    loadCustomersData(q);
                } else if (val.startsWith("SH-") || val.startsWith("BKN")) {
                    navigateTo("shipments");
                    document.getElementById("ship-search-input").value = q;
                    loadShipmentsData("", q);
                } else if (val.length === 11 && (val.startsWith("MSCU") || val.startsWith("CMAU") || val.startsWith("MAEU") || val.startsWith("HLCU") || val.startsWith("COSU") || val.startsWith("ONEU"))) {
                    navigateTo("containers");
                    document.getElementById("cont-search-input").value = q;
                    loadContainersData(q);
                } else {
                    // Default to tracking lookup
                    navigateTo("tracking");
                    document.getElementById("tracking-query-input").value = q;
                    handleTrackShipment(q);
                }
                document.getElementById("global-search-input").value = "";
            }
        });
    }
    
    // 6. Deep linking query check (e.g. ?track=SH-10001)
    const urlParams = new URLSearchParams(window.location.search);
    const trackParam = urlParams.get('track');
    if (trackParam) {
        navigateTo("tracking");
        document.getElementById("tracking-query-input").value = trackParam;
        handleTrackShipment(trackParam);
    }
});

// Sidebar theme switching
function toggleTheme() {
    const currentTheme = document.documentElement.getAttribute("data-theme") || "light";
    const newTheme = currentTheme === "light" ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", newTheme);
    localStorage.setItem("theme", newTheme);
    
    // Toggle button icons
    const icon = document.querySelector(".btn-toggle-theme i");
    if (icon) {
        icon.className = newTheme === "dark" ? "fa-solid fa-sun" : "fa-solid fa-moon";
    }
    
    showToast(`${newTheme.charAt(0).toUpperCase() + newTheme.slice(1)} mode active.`, "info");
}

// Load theme on startup
(function() {
    const savedTheme = localStorage.getItem("theme") || "light";
    document.documentElement.setAttribute("data-theme", savedTheme);
    // Apply icon on onload loop
    window.addEventListener("load", () => {
        const icon = document.querySelector(".btn-toggle-theme i");
        if (icon) {
            icon.className = savedTheme === "dark" ? "fa-solid fa-sun" : "fa-solid fa-moon";
        }
    });
})();

// View navigation router
function navigateTo(viewName) {
    // 1. Toggle Active Link in Sidebar
    const navLinks = document.querySelectorAll(".sidebar .nav-link");
    navLinks.forEach(link => {
        const href = link.getAttribute("href").substring(1);
        if (href === viewName) {
            link.classList.add("active");
        } else {
            link.classList.remove("active");
        }
    });
    
    // 2. Toggle Tab Panels in HTML body
    const panels = document.querySelectorAll(".tab-content-panel");
    panels.forEach(panel => {
        const id = panel.getAttribute("id").replace("-view-panel", "");
        if (id === viewName) {
            panel.classList.add("active");
        } else {
            panel.classList.remove("active");
        }
    });
    
    // 3. Load specific view data
    if (viewName === "dashboard") {
        loadDashboardData();
    } else if (viewName === "customers") {
        loadCustomersData();
    } else if (viewName === "containers") {
        loadContainersData();
    } else if (viewName === "shipments") {
        loadShipmentsData();
    } else if (viewName === "ports") {
        loadPortsData();
    } else if (viewName === "ai") {
        loadAIMetrics();
    } else if (viewName === "audit") {
        loadAuditLogs();
    } else if (viewName === "tracking") {
        if (trackingMap) {
            trackingMap.invalidateSize();
            setTimeout(() => {
                trackingMap.invalidateSize();
            }, 10);
        }
    }
}

// 5. AUDIT LOGS DISPLAY
async function loadAuditLogs() {
    try {
        const data = await apiFetch("/audit?limit=100");
        const tbody = document.getElementById("audit-table-body");
        if (!tbody) return;
        
        tbody.innerHTML = "";
        data.forEach(log => {
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td><small>${formatDate(log.timestamp)}</small></td>
                <td><b>${log.username}</b></td>
                <td><span class="badge bg-secondary">${log.module}</span></td>
                <td><code>${log.action}</code></td>
                <td><small>${log.details}</small></td>
            `;
            tbody.appendChild(tr);
        });
    } catch (err) {
        showToast("Failed to load system audit logs: " + err.message, "error");
    }
}

// UI transition views helper
function toggleAuthCard(viewType) {
    if (viewType === 'register') {
        document.getElementById("login-card").classList.add("d-none");
        document.getElementById("register-card").classList.remove("d-none");
    } else {
        document.getElementById("login-card").classList.remove("d-none");
        document.getElementById("register-card").classList.add("d-none");
    }
}
