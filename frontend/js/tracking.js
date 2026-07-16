// Tracking Module for ShipOps Analytics

let trackingMap = null;
let originMarker = null;
let destMarker = null;
let vesselMarker = null;
let routeLine = null;

function initTrackingMap() {
    if (trackingMap) return;
    
    // Centered globally
    trackingMap = L.map('leaflet-map').setView([20, 0], 2);
    
    L.tileLayer('https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png', {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>',
        subdomains: 'abcd',
        maxZoom: 20
    }).addTo(trackingMap);
}

async function handleTrackShipment(queryVal) {
    if (!queryVal) {
        showToast("Please enter a shipment ID, container number, or booking reference.", "warning");
        return;
    }
    
    const panel = document.getElementById("tracking-results-panel");
    const spinner = document.getElementById("tracking-spinner");
    
    panel.classList.add("d-none");
    spinner.classList.remove("d-none");
    
    try {
        const data = await apiFetch(`/tracking?q=${encodeURIComponent(queryVal)}`);
        
        // 1. Fill Text Data
        document.getElementById("track-shipment-id").innerText = data.shipment_id;
        document.getElementById("track-booking-no").innerText = data.booking_number;
        document.getElementById("track-container-no").innerText = data.container_number || "TBA";
        document.getElementById("track-vessel-name").innerText = data.vessel_name;
        document.getElementById("track-status").innerText = data.status;
        document.getElementById("track-eta").innerText = formatDate(data.eta);
        document.getElementById("track-etd").innerText = formatDate(data.etd);
        document.getElementById("track-progress-bar").style.width = `${data.progress}%`;
        document.getElementById("track-progress-bar").innerText = `${data.progress}%`;
        
        // 2. Delay indicator
        const delayBadge = document.getElementById("track-delay-badge");
        if (data.delay_days > 0) {
            delayBadge.innerText = `${data.delay_days} DAYS DELAYED`;
            delayBadge.className = "badge bg-danger ms-2";
            delayBadge.classList.remove("d-none");
        } else {
            delayBadge.classList.add("d-none");
        }
        
        // 3. Render Leaflet Map Route
        drawRouteOnMap(data.origin_port, data.destination_port, data.current_coordinates, data.progress, data.route_waypoints);
        
        // 4. Render Status Timeline
        renderTimeline(data.timeline);
        
        // 5. QR Code Generation for Mobile Tracking Lookups
        const appUrl = `${window.location.origin}/?track=${data.shipment_id}`;
        document.getElementById("tracking-qr-img").src = `https://api.qrserver.com/v1/create-qr-code/?size=120x120&data=${encodeURIComponent(appUrl)}`;
        
        // Reveal Panel
        panel.classList.remove("d-none");
        
    } catch (err) {
        showToast(err.message || "Shipment tracking failed. Check reference value.", "error");
    } finally {
        spinner.classList.add("d-none");
    }
}

function drawRouteOnMap(origin, dest, current, progress, routeWaypoints) {
    initTrackingMap();
    
    // Remove previous elements from map
    if (originMarker) trackingMap.removeLayer(originMarker);
    if (destMarker) trackingMap.removeLayer(destMarker);
    if (vesselMarker) trackingMap.removeLayer(vesselMarker);
    if (routeLine) trackingMap.removeLayer(routeLine);
    
    // Create Custom HTML DivIcons for beautiful styling matching dark/light mode
    const originIcon = L.divIcon({
        html: '<div style="background-color:#10b981; width:16px; height:16px; border-radius:50%; border:3px solid white; box-shadow:0 2px 4px rgba(0,0,0,0.3)"></div>',
        className: 'custom-map-marker',
        iconSize: [16, 16],
        iconAnchor: [8, 8]
    });
    
    const destIcon = L.divIcon({
        html: '<div style="background-color:#ef4444; width:16px; height:16px; border-radius:50%; border:3px solid white; box-shadow:0 2px 4px rgba(0,0,0,0.3)"></div>',
        className: 'custom-map-marker',
        iconSize: [16, 16],
        iconAnchor: [8, 8]
    });
    
    const vesselIcon = L.divIcon({
        html: '<div style="background-color:#00b4d8; padding:6px; border-radius:50%; border:2px solid white; box-shadow:0 4px 6px rgba(0,0,0,0.3)"><i class="fa-solid fa-ship text-white" style="font-size:14px;"></i></div>',
        className: 'custom-map-marker',
        iconSize: [28, 28],
        iconAnchor: [14, 14]
    });
    
    // Add Markers to Map
    originMarker = L.marker([origin.lat, origin.lon], {icon: originIcon})
        .bindPopup(`<b>Origin Port:</b> ${origin.name} (${origin.code})`)
        .addTo(trackingMap);
        
    destMarker = L.marker([dest.lat, dest.lon], {icon: destIcon})
        .bindPopup(`<b>Destination Port:</b> ${dest.name} (${dest.code})`)
        .addTo(trackingMap);
        
    // Draw connecting path (ocean route approximation using waypoints)
    const pathPoints = routeWaypoints ? routeWaypoints.map(pt => [pt.lat, pt.lon]) : [[origin.lat, origin.lon], [dest.lat, dest.lon]];
    routeLine = L.polyline(pathPoints, {
        color: '#00b4d8',
        weight: 3.5,
        dashArray: '6, 8',
        opacity: 0.8
    }).addTo(trackingMap);
    
    // Add cargo vessel icon if transit is in-progress
    if (progress > 0 && progress < 100) {
        vesselMarker = L.marker([current.lat, current.lon], {icon: vesselIcon})
            .bindPopup(`<b>Cargo Vessel in Transit</b><br/>Voyage Progress: ${progress}%`)
            .addTo(trackingMap);
    }
    
    // Zoom/Fit map bounds to fit route coordinates
    const bounds = L.latLngBounds(pathPoints);
    trackingMap.fitBounds(bounds, {padding: [50, 50]});
}

function renderTimeline(timelineData) {
    const container = document.getElementById("tracking-timeline");
    if (!container) return;
    
    container.innerHTML = "";
    
    timelineData.forEach(event => {
        const item = document.createElement("li");
        item.className = `timeline-item ${event.completed ? 'completed' : ''}`;
        
        item.innerHTML = `
            <div class="timeline-marker"></div>
            <div class="timeline-content ms-2">
                <h6 class="fw-bold mb-0 text-primary-hover">${event.title}</h6>
                <small class="text-secondary d-block" style="font-size:0.75rem;">${event.timestamp}</small>
                <p class="mb-0 mt-1" style="font-size:0.82rem; opacity:0.85;">${event.description}</p>
            </div>
        `;
        container.appendChild(item);
    });
}
