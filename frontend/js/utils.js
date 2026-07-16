// Shared Utilities for ShipOps Analytics

const API_BASE = "/api";

// Toast Alert System
function showToast(message, type = "info") {
    let toastContainer = document.getElementById("toast-container");
    if (!toastContainer) {
        toastContainer = document.createElement("div");
        toastContainer.id = "toast-container";
        toastContainer.style.position = "fixed";
        toastContainer.style.top = "20px";
        toastContainer.style.right = "20px";
        toastContainer.style.zIndex = "9999";
        document.body.appendChild(toastContainer);
    }

    const toast = document.createElement("div");
    toast.className = `toast align-items-center text-white border-0 show m-2 fade-in-up`;
    toast.style.display = "block";
    toast.style.minWidth = "250px";
    
    let bgColor = "#0a192f"; // default Navy
    if (type === "success") bgColor = "#059669";
    else if (type === "error") bgColor = "#ef4444";
    else if (type === "warning") bgColor = "#f59e0b";
    
    toast.style.backgroundColor = bgColor;
    toast.role = "alert";
    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">
                ${message}
            </div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" onclick="this.parentElement.parentElement.remove()"></button>
        </div>
    `;
    
    toastContainer.appendChild(toast);
    setTimeout(() => {
        toast.remove();
    }, 4500);
}

// Global API Fetch wrapper with JWT headers and auto logout
async function apiFetch(url, options = {}) {
    const token = localStorage.getItem("access_token");
    
    options.headers = options.headers || {};
    if (token) {
        options.headers["Authorization"] = `Bearer ${token}`;
    }
    
    try {
        const response = await fetch(`${API_BASE}${url}`, options);
        
        if (response.status === 401) {
            // Token expired or invalid
            localStorage.clear();
            showToast("Session expired. Please log in again.", "warning");
            showLoginView();
            throw new Error("Unauthorized access, redirecting to login");
        }
        
        if (!response.ok) {
            const errData = await response.json().catch(() => ({}));
            const errMsg = errData.detail || `HTTP Error ${response.status}`;
            throw new Error(errMsg);
        }
        
        // Handle file downloads
        const contentType = response.headers.get("content-type");
        if (contentType && (contentType.includes("pdf") || contentType.includes("sheet") || contentType.includes("excel"))) {
            return response; // Return full response to handle download in caller
        }
        
        return await response.json();
    } catch (error) {
        console.error("API Fetch Error:", error.message);
        throw error;
    }
}

function formatCurrency(val) {
    return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(val);
}

function formatDate(dateStr) {
    if (!dateStr) return "N/A";
    const date = new Date(dateStr);
    return date.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
}

// Download helpers
function triggerFileDownload(response, defaultFilename) {
    response.blob().then(blob => {
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        // Parse filename from headers if possible
        const contentDisposition = response.headers.get('content-disposition');
        let filename = defaultFilename;
        if (contentDisposition) {
            const filenameMatch = contentDisposition.match(/filename=(.+)/);
            if (filenameMatch) filename = filenameMatch[1];
        }
        a.download = filename.replace(/["']/g, ''); // strip quotes
        document.body.appendChild(a);
        a.click();
        a.remove();
        window.URL.revokeObjectURL(url);
    });
}

// Simple CSV export
function exportToCSV(filename, headers, rows) {
    let csvContent = "data:text/csv;charset=utf-8,";
    csvContent += headers.join(",") + "\r\n";
    
    rows.forEach(row => {
        const rowStr = row.map(cell => {
            const escaped = String(cell || '').replace(/"/g, '""');
            return `"${escaped}"`;
        }).join(",");
        csvContent += rowStr + "\r\n";
    });
    
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement("a");
    link.setAttribute("href", encodedUri);
    link.setAttribute("download", filename);
    document.body.appendChild(link);
    link.click();
    link.remove();
}
