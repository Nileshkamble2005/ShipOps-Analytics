// AI Delay Prediction Module for ShipOps Analytics

let aiMetricsChart = null;

async function handlePredictDelay(event) {
    if (event) event.preventDefault();
    
    const body = {
        weather: document.getElementById("ai-weather").value,
        distance: parseFloat(document.getElementById("ai-distance").value),
        cargo_type: document.getElementById("ai-cargo").value,
        port_congestion: document.getElementById("ai-congestion").value,
        vessel_speed: parseFloat(document.getElementById("ai-speed").value),
        historical_delay: parseFloat(document.getElementById("ai-hist-delay").value)
    };
    
    // Simple verification
    if (isNaN(body.distance) || isNaN(body.vessel_speed) || isNaN(body.historical_delay)) {
        showToast("Please fill in all numerical fields correctly.", "warning");
        return;
    }
    
    const panel = document.getElementById("ai-results-panel");
    const spinner = document.getElementById("ai-spinner");
    
    panel.classList.add("d-none");
    spinner.classList.remove("d-none");
    
    try {
        const data = await apiFetch("/ai/predict", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(body)
        });
        
        // Render predictions
        const container = document.getElementById("ai-predictions-container");
        container.innerHTML = "";
        
        data.predictions.forEach(p => {
            let riskClass = "bg-success";
            if (p.risk_level === "Medium") riskClass = "bg-warning text-dark";
            else if (p.risk_level === "High") riskClass = "bg-danger";
            
            const isBest = p.algorithm === data.best_algorithm;
            const percentage = Math.round(p.delay_probability * 100);
            
            const card = document.createElement("div");
            card.className = "col-md-4 mb-3";
            card.innerHTML = `
                <div class="card h-100 border-${isBest ? 'primary' : 'secondary'} shadow-sm">
                    ${isBest ? '<div class="card-header bg-primary text-white text-center py-1 fw-bold" style="font-size:0.75rem;">BEST GENERAL ACCURACY</div>' : ''}
                    <div class="card-body">
                        <h6 class="card-title fw-bold text-center mb-3">${p.algorithm}</h6>
                        <div class="d-flex justify-content-center align-items-center flex-column mb-3">
                            <span class="fs-1 fw-bold text-${p.risk_level === 'High' ? 'danger' : p.risk_level === 'Medium' ? 'warning' : 'success'}">${percentage}%</span>
                            <span class="badge ${riskClass} badge-status mt-1">${p.risk_level} RISK</span>
                        </div>
                        <p class="card-text text-secondary" style="font-size:0.85rem;">
                            <b>Suggested Action:</b><br/>
                            ${p.suggested_action}
                        </p>
                    </div>
                </div>
            `;
            container.appendChild(card);
        });
        
        panel.classList.remove("d-none");
        showToast("Delay prediction calculated.", "success");
        
    } catch (err) {
        showToast("Prediction failed: " + err.message, "error");
    } finally {
        spinner.classList.add("d-none");
    }
}

async function loadAIMetrics() {
    try {
        const metrics = await apiFetch("/ai/metrics");
        
        // Clean up previous chart instance
        if (aiMetricsChart) {
            aiMetricsChart.destroy();
        }
        
        const ctx = document.getElementById("chart-ai-metrics");
        if (!ctx) return;
        
        // Render Chart.js comparison
        aiMetricsChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: metrics.map(x => x.algorithm),
                datasets: [
                    {
                        label: 'Accuracy',
                        data: metrics.map(x => x.accuracy),
                        backgroundColor: 'rgba(10, 25, 47, 0.8)',
                        borderColor: '#0a192f',
                        borderWidth: 1
                    },
                    {
                        label: 'Precision',
                        data: metrics.map(x => x.precision),
                        backgroundColor: 'rgba(0, 180, 216, 0.8)',
                        borderColor: '#00b4d8',
                        borderWidth: 1
                    },
                    {
                        label: 'Recall',
                        data: metrics.map(x => x.recall),
                        backgroundColor: 'rgba(16, 185, 129, 0.8)',
                        borderColor: '#10b981',
                        borderWidth: 1
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { position: 'bottom' }
                },
                scales: {
                    y: {
                        min: 0.5, // Metrics should be quite high
                        max: 1.0,
                        ticks: {
                            callback: function(value) { return (value * 100) + '%'; }
                        }
                    }
                }
            }
        });
    } catch (err) {
        showToast("Failed to load model metrics: " + err.message, "error");
    }
}
