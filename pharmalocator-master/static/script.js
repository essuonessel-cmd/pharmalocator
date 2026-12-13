// ── PHARMACY DATA ────────────────────────────────────────────────────────────
// Each pharmacy has lat/lng so Leaflet can place a marker on the map.

// Renamed to samplePharmacies so pharmacies.html can use both
// sample data and DB data side by side without name collision.
const samplePharmacies = [
    {
        id: 1,
        name: "Sligh Pharmacy One",
        location: "Accra",
        address: "Osu, Accra",
        phone: "0240000001",
        opening: "08:00",
        closing: "22:00",
        lat: 5.5571,
        lng: -0.1769
    },
    {
        id: 2,
        name: "Sligh Pharmacy Two",
        location: "Kumasi",
        address: "Adum, Kumasi",
        phone: "0240000002",
        opening: "07:00",
        closing: "21:00",
        lat: 6.6885,
        lng: -1.6244
    },
    {
        id: 3,
        name: "Sligh Pharmacy Three",
        location: "Tema",
        address: "Community 1, Tema",
        phone: "0240000003",
        opening: "00:00",
        closing: "23:59",
        lat: 5.6698,
        lng: -0.0166
    },
    {
        id: 4,
        name: "Sligh Pharmacy Four",
        location: "Accra",
        address: "Madina, Accra",
        phone: "0240000004",
        opening: "09:00",
        closing: "20:00",
        lat: 5.6804,
        lng: -0.1677
    }
];


// ── OPENING STATUS ────────────────────────────────────────────────────────────

function checkOpeningStatus(opening, closing) {
    const now         = new Date();
    const currentTime = now.getHours() * 60 + now.getMinutes();

    const [openHour,  openMinute]  = opening.split(":").map(Number);
    const [closeHour, closeMinute] = closing.split(":").map(Number);

    const openingTime = openHour  * 60 + openMinute;
    const closingTime = closeHour * 60 + closeMinute;

    if (openingTime < closingTime) {
        return currentTime >= openingTime && currentTime < closingTime;
    }
    return currentTime >= openingTime || currentTime < closingTime;
}


// ── PHARMACY CARDS ────────────────────────────────────────────────────────────

function displayPharmacies(pharmacyList) {
    const results     = document.getElementById("pharmacyResults");
    const resultCount = document.getElementById("resultCount");

    if (!results) return;

    results.innerHTML = "";

    if (resultCount) {
        resultCount.textContent = `Found ${pharmacyList.length} sample pharmacies`;
    }

    if (pharmacyList.length === 0) {
        results.innerHTML = "<p>No pharmacies found in this location.</p>";
        return;
    }

    pharmacyList.forEach(pharmacy => {
        const isOpen      = checkOpeningStatus(pharmacy.opening, pharmacy.closing);
        const status      = isOpen ? "OPEN NOW" : "CLOSED";
        const statusClass = isOpen ? "open-status" : "closed-status";

        const card        = document.createElement("div");
        card.className    = "pharmacy-card";

        card.innerHTML = `
            <h3>${pharmacy.name}</h3>
            <p>📍 ${pharmacy.address}</p>
            <p>📞 ${pharmacy.phone}</p>
            <p>🕒 ${pharmacy.opening} - ${pharmacy.closing}</p>
            <p class="${statusClass}">${status}</p>
            <a href="/pharmacies/${pharmacy.id}" class="details-button">View Details</a>
        `;

        results.appendChild(card);
    });
}


// ── SEARCH ────────────────────────────────────────────────────────────────────

function searchPharmacies() {
    const input = document.getElementById("pharmacySearch");
    if (!input) return;

    const query = input.value.trim().toLowerCase();

    if (query === "") {
        alert("Please enter a location.");
        return;
    }

    const filtered = pharmacies.filter(p =>
        p.location.toLowerCase().includes(query) ||
        p.address.toLowerCase().includes(query)
    );

    displayPharmacies(filtered);

    // If the map exists, update its markers too
    if (window._mapInstance) {
        buildMapMarkers(filtered, window._mapInstance);
    }
}


// ── MAP — ALL PHARMACIES PAGE ─────────────────────────────────────────────────
// Called from pharmacies.html after the #map div exists in the DOM.

function buildMapMarkers(pharmacyList, map) {
    // Remove old markers
    if (window._markers) {
        window._markers.forEach(m => map.removeLayer(m));
    }
    window._markers = [];

    if (pharmacyList.length === 0) return;

    const bounds = [];

    pharmacyList.forEach(pharmacy => {
        const isOpen      = checkOpeningStatus(pharmacy.opening, pharmacy.closing);
        const statusLabel = isOpen ? "🟢 OPEN" : "🔴 CLOSED";
        const statusColor = isOpen ? "#16865b" : "#c0392b";

        const marker = L.marker([pharmacy.lat, pharmacy.lng]).addTo(map);

        marker.bindPopup(`
            <div style="min-width:180px; font-family: Arial, sans-serif;">
                <strong style="font-size:15px;">${pharmacy.name}</strong><br>
                <span style="color:#60736a;">📍 ${pharmacy.address}</span><br>
                <span style="color:#60736a;">📞 ${pharmacy.phone}</span><br>
                <span style="color:#60736a;">🕒 ${pharmacy.opening} – ${pharmacy.closing}</span><br>
                <span style="color:${statusColor}; font-weight:bold;">${statusLabel}</span><br><br>
                <a href="/pharmacies/${pharmacy.id}"
                   style="background:#16865b; color:white; padding:7px 12px;
                          border-radius:5px; text-decoration:none; font-size:13px; margin-right:6px;">
                   Details
                </a>
                <a href="https://www.google.com/maps/dir/?api=1&destination=${pharmacy.lat},${pharmacy.lng}"
                   target="_blank"
                   style="background:#1a73e8; color:white; padding:7px 12px;
                          border-radius:5px; text-decoration:none; font-size:13px;">
                   🗺️ Y aller
                </a>
            </div>
        `);

        window._markers.push(marker);
        bounds.push([pharmacy.lat, pharmacy.lng]);
    });

    // Fit the map to show all markers
    if (bounds.length > 1) {
        map.fitBounds(bounds, { padding: [40, 40] });
    } else {
        map.setView(bounds[0], 14);
    }
}


function initPharmaciesMap() {
    const mapDiv = document.getElementById("map");
    if (!mapDiv || typeof L === "undefined") return;

    const map = L.map("map").setView([7.9465, -1.0232], 7); // Ghana center
    window._mapInstance = map;

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
        maxZoom: 19
    }).addTo(map);

    // Try to show the user's own location
    if (navigator.geolocation) {
        navigator.geolocation.getCurrentPosition(pos => {
            const userLat = pos.coords.latitude;
            const userLng = pos.coords.longitude;

            L.circleMarker([userLat, userLng], {
                radius: 8,
                color: "#1a73e8",
                fillColor: "#4285f4",
                fillOpacity: 0.9
            })
            .addTo(map)
            .bindPopup("📍 You are here");
        });
    }

    buildMapMarkers(pharmacies, map);
}


// ── MAP — PHARMACY DETAILS PAGE ───────────────────────────────────────────────
// pharmacyId is injected by the template as a global variable.

function initDetailMap() {
    const mapDiv = document.getElementById("detailMap");
    if (!mapDiv || typeof L === "undefined") return;

    // pharmacyDetailId must be set by the template before this script runs
    const pharmacy = pharmacies.find(p => p.id === window.pharmacyDetailId);
    if (!pharmacy) {
        mapDiv.innerHTML = "<p style='padding:20px;color:#c0392b;'>Map not available for this pharmacy.</p>";
        return;
    }

    const map = L.map("detailMap", {
        scrollWheelZoom: false,
        zoomControl:     true,
        doubleClickZoom: true
    }).setView([pharmacy.lat, pharmacy.lng], 15);

    map.on("focus", () => map.scrollWheelZoom.enable());
    map.on("blur",  () => map.scrollWheelZoom.disable());

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
        maxZoom: 19
    }).addTo(map);

    const isOpen      = checkOpeningStatus(pharmacy.opening, pharmacy.closing);
    const statusLabel = isOpen ? "🟢 OPEN NOW" : "🔴 CLOSED";

    L.marker([pharmacy.lat, pharmacy.lng])
        .addTo(map)
        .bindPopup(`<strong>${pharmacy.name}</strong><br>${pharmacy.address}<br>${statusLabel}`)
        .openPopup();

    // User location + route button
    if (navigator.geolocation) {
        navigator.geolocation.getCurrentPosition(pos => {
            const uLat = pos.coords.latitude;
            const uLng = pos.coords.longitude;

            L.circleMarker([uLat, uLng], {
                radius: 8,
                color: "#1a73e8",
                fillColor: "#4285f4",
                fillOpacity: 0.9
            }).addTo(map).bindPopup("📍 You are here");

            // Update the "Y aller" button with user's real position
            const btn = document.getElementById("directionsBtn");
            if (btn) {
                btn.href = `https://www.google.com/maps/dir/?api=1&origin=${uLat},${uLng}&destination=${pharmacy.lat},${pharmacy.lng}`;
            }
        });
    }
}


// ── BOOTSTRAP ─────────────────────────────────────────────────────────────────

// Pharmacy cards on the list page (static fallback, no map)
if (document.getElementById("pharmacyResults")) {
    displayPharmacies(pharmacies);
}

// Maps boot after DOM is ready
document.addEventListener("DOMContentLoaded", () => {
    initPharmaciesMap();
    initDetailMap();
});
