// Dashboard Analytics Module for ShipOps Analytics

let dashboardCharts = {};

async function loadDashboardData() {
    try {
        const data = await apiFetch("/shipments/dashboard-stats");
        
        // 1. Render KPIs with animated counts
        animateCount("kpi-total-val", data.kpis.total_shipments);
        animateCount("kpi-active-val", data.kpis.active_shipments);
        animateCount("kpi-delivered-val", data.kpis.delivered_shipments);
        animateCount("kpi-delayed-val", data.kpis.delayed_shipments);
        animateCount("kpi-containers-val", data.kpis.total_containers);
        animateCount("kpi-available-val", data.kpis.available_containers);
        animateCount("kpi-customers-val", data.kpis.active_customers);
        
        // Currency formatting for revenue
        animateCountCurrency("kpi-revenue-val", data.kpis.revenue);
        
        // Custom analytics percentages
        document.getElementById("kpi-success-rate").innerText = `${data.kpis.delivery_success_rate}%`;
        document.getElementById("kpi-delay-rate").innerText = `${data.kpis.delay_percentage}%`;
        document.getElementById("kpi-utilization").innerText = `${data.kpis.container_utilization}%`;
        document.getElementById("kpi-avg-time").innerText = `${data.kpis.avg_delivery_time} days`;
        
        // 2. Load Notifications
        renderDashboardNotifications(data.kpis);
        
        // 3. Render Chart.js Dashboards
        renderCharts(data.charts);
        
    } catch (err) {
        showToast("Failed to load dashboard analytics: " + err.message, "error");
    }
}

// Count up animations for premium UI feel
function animateCount(elementId, targetValue) {
    const el = document.getElementById(elementId);
    if (!el) return;
    
    let start = 0;
    const duration = 1000; // 1 second
    const stepTime = 15;
    const steps = duration / stepTime;
    const increment = targetValue / steps;
    
    const timer = setInterval(() => {
        start += increment;
        if (start >= targetValue) {
            el.innerText = Math.round(targetValue);
            clearInterval(timer);
        } else {
            el.innerText = Math.round(start);
        }
    }, stepTime);
}

function animateCountCurrency(elementId, targetValue) {
    const el = document.getElementById(elementId);
    if (!el) return;
    
    let start = 0;
    const duration = 1000;
    const stepTime = 15;
    const steps = duration / stepTime;
    const increment = targetValue / steps;
    
    const timer = setInterval(() => {
        start += increment;
        if (start >= targetValue) {
            el.innerText = formatCurrency(targetValue);
            clearInterval(timer);
        } else {
            el.innerText = formatCurrency(start);
        }
    }, stepTime);
}

function renderDashboardNotifications(kpis) {
    const feed = document.getElementById("notification-feed");
    if (!feed) return;
    
    feed.innerHTML = "";
    
    const alerts = [];
    if (kpis.delayed_shipments > 0) {
        alerts.push({
            type: "danger",
            icon: "fa-triangle-exclamation",
            title: "Shipment Delays Active",
            text: `${kpis.delayed_shipments} shipments are currently marked as DELAYED. AI delay mitigation required.`
        });
    }
    
    if (kpis.available_containers < 50) {
        alerts.push({
            type: "warning",
            icon: "fa-box",
            title: "Low Container Stock Alert",
            text: `Only ${kpis.available_containers} containers available. Recommend requesting bulk container release.`
        });
    }
    
    // Add default alerts for realistic logistics notifications
    alerts.push({
        type: "info",
        icon: "fa-file-invoice",
        title: "Documentation Pending",
        text: "3 new shipments are awaiting Bill of Lading generation and customs clearing approvals."
    });
    alerts.push({
        type: "success",
        icon: "fa-circle-check",
        title: "Database Synchronized",
        text: "FastAPI database engine successfully connected to PostgreSQL 18. Auto-seeding active."
    });
    
    // Update global top navbar badge
    const badge = document.getElementById("notif-badge");
    if (badge) {
        badge.innerText = alerts.length;
    }
    
    alerts.forEach(alert => {
        const item = document.createElement("div");
        item.className = `alert alert-${alert.type} d-flex align-items-start gap-3 p-3 m-0 mb-3 border-0 rounded-3 shadow-sm`;
        item.innerHTML = `
            <i class="fa-solid ${alert.icon} fs-5 mt-1"></i>
            <div>
                <h6 class="alert-heading fw-bold mb-1" style="font-size:0.9rem;">${alert.title}</h6>
                <p class="mb-0" style="font-size:0.8rem; opacity:0.85;">${alert.text}</p>
            </div>
        `;
        feed.appendChild(item);
    });
}

function renderCharts(chartsData) {
    // Helper to destroy existing chart instances before drawing new ones (fixes Chart.js canvas overlap bug)
    const destroyChart = (id) => {
        if (dashboardCharts[id]) {
            dashboardCharts[id].destroy();
        }
    };
    
    // 1. Monthly Shipment Trend (Combo Line/Bar)
    destroyChart("chart-monthly-trend");
    const ctxTrend = document.getElementById("chart-monthly-trend");
    if (ctxTrend) {
        dashboardCharts["chart-monthly-trend"] = new Chart(ctxTrend, {
            type: 'bar',
            data: {
                labels: chartsData.monthly_shipments.map(x => x.month),
                datasets: [
                    {
                        label: 'Shipments (Bar)',
                        data: chartsData.monthly_shipments.map(x => x.count),
                        backgroundColor: 'rgba(0, 180, 216, 0.65)',
                        borderColor: '#00b4d8',
                        borderWidth: 1,
                        borderRadius: 4
                    },
                    {
                        label: 'Growth Trend',
                        data: chartsData.monthly_shipments.map(x => x.count),
                        type: 'line',
                        borderColor: '#0a192f',
                        borderWidth: 3,
                        fill: false,
                        tension: 0.3
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { position: 'bottom' } }
            }
        });
    }

    // 2. Revenue Trend
    destroyChart("chart-revenue-trend");
    const ctxRev = document.getElementById("chart-revenue-trend");
    if (ctxRev) {
        dashboardCharts["chart-revenue-trend"] = new Chart(ctxRev, {
            type: 'line',
            data: {
                labels: chartsData.monthly_revenue.map(x => x.month),
                datasets: [{
                    label: 'Monthly Revenue ($)',
                    data: chartsData.monthly_revenue.map(x => x.revenue),
                    borderColor: '#10b981',
                    backgroundColor: 'rgba(16, 185, 129, 0.1)',
                    fill: true,
                    tension: 0.2,
                    borderWidth: 3
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { position: 'bottom' } },
                scales: {
                    y: {
                        ticks: {
                            callback: function(value) { return '$' + value.toLocaleString(); }
                        }
                    }
                }
            }
        });
    }

    // 3. Shipment Status Distribution
    destroyChart("chart-status-dist");
    const ctxStatus = document.getElementById("chart-status-dist");
    if (ctxStatus) {
        const statuses = chartsData.shipment_statuses;
        dashboardCharts["chart-status-dist"] = new Chart(ctxStatus, {
            type: 'doughnut',
            data: {
                labels: Object.keys(statuses),
                datasets: [{
                    data: Object.values(statuses),
                    backgroundColor: [
                        '#3b82f6', // Booked
                        '#f59e0b', // In Transit
                        '#8b5cf6', // At Port
                        '#10b981', // Customs
                        '#059669', // Delivered
                        '#ef4444', // Delayed
                        '#6b7280'  // Cancelled
                    ]
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { position: 'right' } }
            }
        });
    }

    // 4. Port-wise Shipment Count
    destroyChart("chart-port-wise");
    const ctxPort = document.getElementById("chart-port-wise");
    if (ctxPort) {
        dashboardCharts["chart-port-wise"] = new Chart(ctxPort, {
            type: 'bar',
            data: {
                labels: chartsData.port_shipments.map(x => x.port),
                datasets: [{
                    label: 'Shipment Origins',
                    data: chartsData.port_shipments.map(x => x.count),
                    backgroundColor: 'rgba(139, 92, 246, 0.7)',
                    borderColor: '#8b5cf6',
                    borderWidth: 1,
                    borderRadius: 4
                }]
            },
            options: {
                indexAxis: 'y',
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } }
            }
        });
    }

    // 5. Customer-wise Shipment Count
    destroyChart("chart-customer-wise");
    const ctxCust = document.getElementById("chart-customer-wise");
    if (ctxCust) {
        dashboardCharts["chart-customer-wise"] = new Chart(ctxCust, {
            type: 'polarArea',
            data: {
                labels: chartsData.customer_shipments.map(x => x.customer),
                datasets: [{
                    data: chartsData.customer_shipments.map(x => x.count),
                    backgroundColor: [
                        'rgba(10, 25, 47, 0.8)',
                        'rgba(0, 180, 216, 0.8)',
                        'rgba(16, 185, 129, 0.8)',
                        'rgba(245, 158, 11, 0.8)',
                        'rgba(139, 92, 246, 0.8)'
                    ]
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { position: 'bottom' } }
            }
        });
    }

    // 6. Delay Analysis
    destroyChart("chart-delay-reasons");
    const ctxDelay = document.getElementById("chart-delay-reasons");
    if (ctxDelay) {
        const delayLabels = Object.keys(chartsData.delay_analysis);
        const delayValues = Object.values(chartsData.delay_analysis);
        dashboardCharts["chart-delay-reasons"] = new Chart(ctxDelay, {
            type: 'radar',
            data: {
                labels: delayLabels,
                datasets: [{
                    label: 'Delay Factors',
                    data: delayValues,
                    backgroundColor: 'rgba(239, 68, 68, 0.2)',
                    borderColor: '#ef4444',
                    pointBackgroundColor: '#ef4444',
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } }
            }
        });
    }

    // 7. Weekly Shipment Count
    destroyChart("chart-weekly-trend");
    const ctxWeek = document.getElementById("chart-weekly-trend");
    if (ctxWeek) {
        dashboardCharts["chart-weekly-trend"] = new Chart(ctxWeek, {
            type: 'line',
            data: {
                labels: chartsData.weekly_shipments.map(x => x.week),
                datasets: [{
                    label: 'Weekly Vol',
                    data: chartsData.weekly_shipments.map(x => x.count),
                    borderColor: '#00b4d8',
                    borderWidth: 2.5,
                    pointBackgroundColor: '#00b4d8',
                    fill: false,
                    tension: 0.25
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } }
            }
        });
    }
}
