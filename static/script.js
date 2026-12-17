// Sample pharmarcy array

const pharmacies = window.pharmacies || [];


// CHECK PHARMACY OPENING STATUS

function checkOpeningStatus(opening, closing) {

    const now = new Date();

    const currentTime =
        now.getHours() * 60 + now.getMinutes();

    const [openHour, openMinute] = opening.split(":").map(Number);
    const [closeHour, closeMinute] = closing.split(":").map(Number);

    const openingTime = openHour * 60 + openMinute;
    const closingTime = closeHour * 60 + closeMinute;

    let isOpen;

    if (openingTime < closingTime) {
        isOpen = currentTime >= openingTime &&
                 currentTime < closingTime;
    } else {
        isOpen = currentTime >= openingTime ||
                 currentTime < closingTime;
    }

    return isOpen;
}


// DISPLAY PHARMACIES

function displayPharmacies(pharmacyList) {

    const results = document.getElementById("pharmacyResults");
    const resultCount = document.getElementById("resultCount");

    if (!results) return;

    results.innerHTML = "";

    if (resultCount) {
        resultCount.textContent =
            `Found ${pharmacyList.length} pharmacies`;
    }

    if (pharmacyList.length === 0) {
        results.innerHTML = "<p>No approved pharmacies found.</p>";
        return;
    }

    // Get current Ghana day and time
    const ghanaTime = new Intl.DateTimeFormat("en-GB", {
        timeZone: "Africa/Accra",
        weekday: "long",
        hour: "2-digit",
        minute: "2-digit",
        hourCycle: "h23"
    }).formatToParts(new Date());

    const today = ghanaTime.find(
        part => part.type === "weekday"
    ).value;

    const currentTime =
        ghanaTime.find(part => part.type === "hour").value +
        ":" +
        ghanaTime.find(part => part.type === "minute").value;

    const days = [
        "Monday", "Tuesday", "Wednesday",
        "Thursday", "Friday", "Saturday", "Sunday"
    ];

    pharmacyList.forEach(pharmacy => {

        const weeklyHours = pharmacy.weekly_hours || [];

        const todaySchedule = weeklyHours.find(
            item => item.day === today
        );

        let status = "HOURS NOT AVAILABLE";
        let statusClass = "closed-status";
        let displayHours = "Not provided";

        if (todaySchedule) {

            if (todaySchedule.is_closed) {

                status = "CLOSED TODAY";
                displayHours = "Closed";

            } else {

                const opening = todaySchedule.opening_time;
                const closing = todaySchedule.closing_time;

                displayHours = `${opening} - ${closing}`;

                if (opening && closing) {

                    let isOpen = false;

                    if (opening < closing) {
                        isOpen =
                            currentTime >= opening &&
                            currentTime < closing;
                    } else {
                        isOpen = currentTime >= opening;
                    }

                    // Check whether yesterday's overnight
                    // schedule is still active.
                    const todayIndex = days.indexOf(today);
                    const previousDay =
                        days[(todayIndex + 6) % 7];

                    const previousSchedule = weeklyHours.find(
                        item => item.day === previousDay
                    );

                    if (
                        !isOpen &&
                        previousSchedule &&
                        !previousSchedule.is_closed &&
                        previousSchedule.opening_time >
                            previousSchedule.closing_time &&
                        currentTime < previousSchedule.closing_time
                    ) {
                        isOpen = true;
                    }

                    status = isOpen ? "OPEN NOW" : "CLOSED NOW";

                    statusClass = isOpen
                        ? "open-status"
                        : "closed-status";
                }
            }
        }

        const card = document.createElement("div");

        card.className = "pharmacy-card";

        card.innerHTML = `
            <h3>${pharmacy.pharmacy_name}</h3>

            <p>📍 ${pharmacy.address}, ${pharmacy.location}</p>

            <p>📞 ${pharmacy.phone}</p>

            <p>🕒 Today's Hours: ${displayHours}</p>

            <p class="${statusClass}">${status}</p>

            <a href="/pharmacy-details?id=${pharmacy.id}"
               class="details-button">
               View Details
            </a>
        `;

        results.appendChild(card);

    });
}

// SEARCH PHARMACIES

function searchPharmacies() {

    const searchInput = document
        .getElementById("pharmacySearch")
        .value.trim()
        .toLowerCase();

    const openOnly = document.getElementById("openNowFilter")?.checked || false;

    let filteredPharmacies = pharmacies.filter(pharmacy => {

        const location = (pharmacy.location || "").toLowerCase();
        const address = (pharmacy.address || "").toLowerCase();
        const name = (pharmacy.pharmacy_name || "").toLowerCase();

        const matchesSearch =
            location.includes(searchInput) ||
            address.includes(searchInput) ||
            name.includes(searchInput);

        return matchesSearch;
    });

    if (openOnly) {
        filteredPharmacies = filteredPharmacies.filter(pharmacy => {

            const weeklyHours = pharmacy.weekly_hours || [];

            const ghanaParts = new Intl.DateTimeFormat("en-GB", {
                timeZone: "Africa/Accra",
                weekday: "long",
                hour: "2-digit",
                minute: "2-digit",
                hourCycle: "h23"
            }).formatToParts(new Date());

            const today = ghanaParts.find(
                part => part.type === "weekday"
            ).value;

            const currentTime =
                ghanaParts.find(part => part.type === "hour").value +
                ":" +
                ghanaParts.find(part => part.type === "minute").value;

            const todaySchedule = weeklyHours.find(
                item => item.day === today
            );

            if (!todaySchedule || todaySchedule.is_closed) {
                return false;
            }

            return currentTime >= todaySchedule.opening_time &&
                   currentTime < todaySchedule.closing_time;
        });
    }

    displayPharmacies(filteredPharmacies);
}


// DISPLAY ALL PHARMACIES WHEN PAGE LOADS

if (document.getElementById("pharmacyResults")) {

    displayPharmacies(pharmacies);

}

// PHARMACY DETAILS PAGE

function showPharmacyDetails() {

    const pharmacy = window.pharmacy;

    const detailsContainer = document.getElementById("pharmacyDetails");

    if (!detailsContainer) return;

    if (!pharmacy) {
        detailsContainer.innerHTML = "<h2>Pharmacy not found.</h2>";
        return;
    }

    const opening = pharmacy.opening_time;
    const closing = pharmacy.closing_time;

    const hasHours = opening && closing;

    const isOpen = hasHours
        ? checkOpeningStatus(opening, closing)
        : false;

    const status = !hasHours
        ? "HOURS NOT AVAILABLE"
        : isOpen ? "OPEN NOW" : "CLOSED";

    const statusClass = isOpen
        ? "open-status"
        : "closed-status";

    detailsContainer.innerHTML = `

        <h2>${pharmacy.pharmacy_name}</h2>

        <p><strong>Location:</strong> ${pharmacy.location}</p>

        <p><strong>Address:</strong> ${pharmacy.address}</p>

        <p><strong>Phone:</strong>
            <a href="tel:${pharmacy.phone}">${pharmacy.phone}</a>
        </p>

        <p><strong>Operating Hours:</strong>
            ${hasHours ? opening + " - " + closing : "Not provided"}
        </p>

        <p><strong>About:</strong>
            ${pharmacy.description || "No description available."}
        </p>

        <p class="${statusClass}">${status}</p>

        <a href="tel:${pharmacy.phone}" class="details-button">
            Call Pharmacy
        </a>

    `;
}


// Run the function to 

showPharmacyDetails();

// INTERACTIVE PHARMACY MAP


function initializePharmacyMap() {

    const mapElement = document.getElementById("map");

    if (!mapElement || typeof L === "undefined") return;

    const pharmacy = window.pharmacy;

    if (!pharmacy) return;

    const latitude = Number(pharmacy.latitude);
    const longitude = Number(pharmacy.longitude);

    if (
        pharmacy.latitude == null ||
        pharmacy.longitude == null ||
        !Number.isFinite(latitude) ||
        !Number.isFinite(longitude) ||
        latitude < -90 || latitude > 90 ||
        longitude < -180 || longitude > 180
    ) {
        mapElement.innerHTML = "Pharmacy location is not available.";
        return;
    }

    const coordinates = [latitude, longitude];

    const map = L.map("map").setView(coordinates, 15);

    L.tileLayer("https://tile.openstreetmap.de/{z}/{x}/{y}.png", {
        attribution: '&copy; OpenStreetMap contributors'
    }).addTo(map);

    L.marker(coordinates)
        .addTo(map)
        .bindPopup(
            `<b>${pharmacy.pharmacy_name}</b><br>${pharmacy.address}`
        )
        .openPopup();
}

// Initialize map
initializePharmacyMap();

// PHARMACY OWNER LOCATION MAP

function initializeOwnerMap() {

    const mapElement = document.getElementById("ownerMap");

    if (!mapElement || typeof L === "undefined") {
        return;
    }

    // Default map position: Accra, Ghana
    const map = L.map("ownerMap").setView([5.6037, -0.1870], 12);

    // Load map tiles
    L.tileLayer("https://tile.openstreetmap.de/{z}/{x}/{y}.png", {
         attribution: '&copy; OpenStreetMap contributors'
    }).addTo(map);

    let marker;

    // Select location by clicking the map
    map.on("click", function(event) {

        const latitude = event.latlng.lat;
        const longitude = event.latlng.lng;

        if (marker) {
            map.removeLayer(marker);
        }

        marker = L.marker([latitude, longitude]).addTo(map);

        marker.bindPopup("Selected Pharmacy Location").openPopup();

        document.getElementById("latitude").value = latitude;
        document.getElementById("longitude").value = longitude;

    });

}

initializeOwnerMap();

function updateOpeningStatus() {

    const statusElement = document.getElementById("openingStatus");

    if (!statusElement) return;

    const weeklyHours = window.weeklyHours || [];

    // Get current Ghana day and time
    const ghanaTime = new Date().toLocaleString("en-GB", {
        timeZone: "Africa/Accra",
        weekday: "long",
        hour: "2-digit",
        minute: "2-digit",
        hourCycle: "h23"
    });

    const parts = ghanaTime.split(" ");

    const today = parts[0];
    const currentTime = parts[1];

    const todayHours = weeklyHours.find(
        item => item.day === today
    );

    if (!todayHours) {
        statusElement.textContent = "Opening hours unavailable";
        return;
    }

    if (todayHours.is_closed) {
        statusElement.textContent = "CLOSED TODAY";
        statusElement.style.color = "red";
        return;
    }

    const opening = todayHours.opening_time;
    const closing = todayHours.closing_time;

    if (!opening || !closing) {
        statusElement.textContent = "Opening hours unavailable";
        return;
    }

    const isOpen = currentTime >= opening && currentTime < closing;

    if (isOpen) {
        statusElement.textContent = "OPEN NOW";
        statusElement.style.color = "green";
    } else {
        statusElement.textContent = "CLOSED NOW";
        statusElement.style.color = "red";
    }
}

// Update status immediately
updateOpeningStatus();

// Refresh status every minute
setInterval(updateOpeningStatus, 60000);

function findNearbyPharmacies() {

    const message = document.getElementById("locationMessage");

    if (!navigator.geolocation) {
        message.textContent = "Your browser does not support location services.";
        return;
    }

    message.textContent = "Getting your location...";

    navigator.geolocation.getCurrentPosition(

        function(position) {

            const userLat = position.coords.latitude;
            const userLon = position.coords.longitude;

            function calculateDistance(lat1, lon1, lat2, lon2) {

                const earthRadius = 6371;

                const dLat = (lat2 - lat1) * Math.PI / 180;
                const dLon = (lon2 - lon1) * Math.PI / 180;

                const a =
                    Math.sin(dLat / 2) ** 2 +
                    Math.cos(lat1 * Math.PI / 180) *
                    Math.cos(lat2 * Math.PI / 180) *
                    Math.sin(dLon / 2) ** 2;

                const c = 2 * Math.atan2(
                    Math.sqrt(a),
                    Math.sqrt(1 - a)
                );

                return earthRadius * c;
            }

            const nearbyPharmacies = pharmacies
                .filter(pharmacy =>
                    pharmacy.latitude != null &&
                    pharmacy.longitude != null &&
                    Number.isFinite(Number(pharmacy.latitude)) &&
                    Number.isFinite(Number(pharmacy.longitude))
                )
                .map(pharmacy => {

                    const distance = calculateDistance(
                        userLat,
                        userLon,
                        Number(pharmacy.latitude),
                        Number(pharmacy.longitude)
                    );

                    return {
                        ...pharmacy,
                        distanceKm: distance
                    };

                })
                .sort((a, b) => a.distanceKm - b.distanceKm);

            if (nearbyPharmacies.length === 0) {
                message.textContent =
                    "No pharmacies with available map locations were found.";
                displayPharmacies([]);
                return;
            }

            message.textContent =
                "Pharmacies sorted by distance from your location.";

            displayPharmacies(nearbyPharmacies);

        },

        function(error) {

            if (error.code === 1) {
                message.textContent = "Location permission was denied.";
            } else if (error.code === 2) {
                message.textContent = "Your location could not be determined.";
            } else {
                message.textContent = "Location request timed out.";
            }

        },

        {
            enableHighAccuracy: true,
            timeout: 15000,
            maximumAge: 0
        }

    );
}

// GOOGLE MAPS: DISPLAY ALL APPROVED PHARMACIES

function initPharmacyMap() {

    const mapElement = document.getElementById("pharmacyMap");

    if (!mapElement) return;

    // Default map position: Accra, Ghana
    const map = new google.maps.Map(mapElement, {
        center: { lat: 5.6037, lng: -0.1870 },
        zoom: 11
    });

    const infoWindow = new google.maps.InfoWindow();

    const bounds = new google.maps.LatLngBounds();

    let markerCount = 0;

    // Escape pharmacy data before displaying it in HTML
    function escapeHTML(value) {
        return String(value ?? "").replace(/[&<>"']/g, character => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"
        })[character]);
    }

    pharmacies.forEach(pharmacy => {

        if (
            pharmacy.latitude == null ||
            pharmacy.longitude == null
        ) {
            return;
        }

        const latitude = Number(pharmacy.latitude);
        const longitude = Number(pharmacy.longitude);

        if (
            !Number.isFinite(latitude) ||
            !Number.isFinite(longitude) ||
            latitude < -90 || latitude > 90 ||
            longitude < -180 || longitude > 180
        ) {
            return;
        }

        const position = {
            lat: latitude,
            lng: longitude
        };

        const marker = new google.maps.Marker({
            position: position,
            map: map,
            title: pharmacy.pharmacy_name
        });

        markerCount++;

        bounds.extend(position);

        const weeklyHours = (pharmacy.weekly_hours || [])
            .map(hour => {
                const hours = hour.is_closed
                    ? "Closed"
                    : `${escapeHTML(hour.opening_time)} - ${escapeHTML(hour.closing_time)}`;

                return `<p>${escapeHTML(hour.day)}: ${hours}</p>`;
            })
            .join("");

        const infoContent = `
            <div style="max-width:250px">
                <h3>${escapeHTML(pharmacy.pharmacy_name)}</h3>

                <p>📍 ${escapeHTML(pharmacy.address)}</p>

                <p>${escapeHTML(pharmacy.location)}</p>

                <p>📞 ${escapeHTML(pharmacy.phone)}</p>

                <p>${escapeHTML(pharmacy.description || "No description available.")}</p>

                <h4>Weekly Operating Hours</h4>

                ${weeklyHours || "<p>Hours not available.</p>"}

                <a href="/pharmacy-details?id=${encodeURIComponent(pharmacy.id)}">
                    View Pharmacy Details
                </a>
            </div>
        `;

        marker.addListener("click", function() {

            infoWindow.setContent(infoContent);

            infoWindow.open({
                anchor: marker,
                map: map
            });

        });

    });

    // Zoom to show all pharmacies
    if (markerCount > 0) {
        map.fitBounds(bounds);
    } else {
        mapElement.insertAdjacentHTML(
            "beforebegin",
            "<p>No pharmacies with registered coordinates were found.</p>"
        );
    }

}