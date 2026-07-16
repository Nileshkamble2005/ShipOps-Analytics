// Authentication Module for ShipOps Analytics

async function handleLogin(username, password) {
    try {
        const data = await apiFetch("/auth/login", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ username, password })
        });
        
        localStorage.setItem("access_token", data.access_token);
        localStorage.setItem("username", data.username);
        localStorage.setItem("role", data.role);
        
        showToast(`Welcome back, ${data.username}!`, "success");
        initAppSession();
    } catch (err) {
        showToast(err.message || "Login failed. Check your credentials.", "error");
    }
}

async function handleRegister(username, email, password, role) {
    try {
        await apiFetch("/auth/register", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ username, email, password, role })
        });
        
        showToast("Registration successful! Please login.", "success");
        showLoginView();
    } catch (err) {
        showToast(err.message || "Registration failed.", "error");
    }
}

async function handleLogout() {
    try {
        await apiFetch("/auth/logout", { method: "POST" }).catch(() => {});
    } finally {
        localStorage.clear();
        showToast("Logged out successfully.", "info");
        showLoginView();
    }
}

function initAppSession() {
    const username = localStorage.getItem("username");
    const role = localStorage.getItem("role");
    
    // Set user labels in top navbar
    document.getElementById("nav-username").innerText = username;
    document.getElementById("nav-role").innerText = role;
    
    // Toggle Admin-only menu options in sidebar
    const adminElements = document.querySelectorAll(".admin-only");
    if (role === "Admin") {
        adminElements.forEach(el => el.classList.remove("d-none"));
    } else {
        adminElements.forEach(el => el.classList.add("d-none"));
    }
    
    // Check pending track query (landing page search redirect)
    const pendingQuery = localStorage.getItem("pending_track_query");
    if (pendingQuery) {
        localStorage.removeItem("pending_track_query");
        showAppLayout();
        navigateTo("tracking");
        document.getElementById("tracking-query-input").value = pendingQuery;
        handleTrackShipment(pendingQuery);
        return;
    }
    
    // Load default view (Dashboard)
    showAppLayout();
    navigateTo("dashboard");
}

function checkAuthState() {
    const token = localStorage.getItem("access_token");
    if (token) {
        initAppSession();
    } else {
        showHomeView();
    }
}

// UI Views toggling
function showHomeView() {
    document.getElementById("home-view").classList.remove("d-none");
    document.getElementById("auth-view").classList.add("d-none");
    document.getElementById("app-view").classList.add("d-none");
}

function showLoginView() {
    document.getElementById("home-view").classList.add("d-none");
    document.getElementById("auth-view").classList.remove("d-none");
    document.getElementById("app-view").classList.add("d-none");
}

function showAppLayout() {
    document.getElementById("home-view").classList.add("d-none");
    document.getElementById("auth-view").classList.add("d-none");
    document.getElementById("app-view").classList.remove("d-none");
}
