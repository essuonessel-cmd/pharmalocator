// SAMPLE PHARMACY DATA

const pharmacies = [
    {
        id: 1,
        name: "Sligh Pharmacy One",
        location: "Accra",
        address: "Osu, Accra",
        phone: "0240000001",
        opening: "08:00",
        closing: "22:00"
    },

    {
        id: 2,
        name: "Sligh Pharmacy Two",
        location: "Kumasi",
        address: "Adum, Kumasi",
        phone: "0240000002",
        opening: "07:00",
        closing: "21:00"
    },

    {
        id: 3,
        name: "Sligh Pharmacy Three",
        location: "Tema",
        address: "Community 1, Tema",
        phone: "0240000003",
        opening: "00:00",
        closing: "23:59"
    },

    {
        id: 4,
        name: "Sligh Pharmacy Four",
        location: "Accra",
        address: "Madina, Accra",
        phone: "0240000004",
        opening: "09:00",
        closing: "20:00"
    }
];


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
            `Found ${pharmacyList.length} sample pharmacies`;
    }

    if (pharmacyList.length === 0) {

        results.innerHTML = "<p>No pharmacies found in this location.</p>";

        return;
    }

    pharmacyList.forEach(pharmacy => {

        const isOpen = checkOpeningStatus(
            pharmacy.opening,
            pharmacy.closing
        );

        const status = isOpen ? "OPEN NOW" : "CLOSED";

        const statusClass = isOpen
            ? "open-status"
            : "closed-status";

        const card = document.createElement("div");

        card.className = "pharmacy-card";

        card.innerHTML = `
            <h3>${pharmacy.name}</h3>

            <p>📍 ${pharmacy.address}</p>

            <p>📞 ${pharmacy.phone}</p>

            <p>🕒 ${pharmacy.opening} - ${pharmacy.closing}</p>

            <p class="${statusClass}">${status}</p>

            <a href="pharmacy_details.html?id=${pharmacy.id}"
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

    if (searchInput === "") {

        alert("Please enter a location.");

        return;
    }

    const filteredPharmacies = pharmacies.filter(pharmacy => {

        return pharmacy.location.toLowerCase().includes(searchInput) ||
               pharmacy.address.toLowerCase().includes(searchInput);

    });

    displayPharmacies(filteredPharmacies);

}


// DISPLAY ALL PHARMACIES WHEN PAGE LOADS

if (document.getElementById("pharmacyResults")) {

    displayPharmacies(pharmacies);

}

// PHARMACY DETAILS PAGE

function showPharmacyDetails() {

    const detailsContainer = document.getElementById(
        "pharmacyDetails"
    );

    if (!detailsContainer) return;

    // Get pharmacy ID from the URL

    const params = new URLSearchParams(window.location.search);

    const pharmacyId = Number(params.get("id"));

    // Find the selected pharmacy

    const pharmacy = pharmacies.find(
        item => item.id === pharmacyId
    );

    // Check whether pharmacy exists

    if (!pharmacy) {

        detailsContainer.innerHTML = `
            <h2>Pharmacy Not Found</h2>
            <p>We couldn't find this pharmacy.</p>
        `;

        return;
    }

    // Check opening status

    const isOpen = checkOpeningStatus(
        pharmacy.opening,
        pharmacy.closing
    );

    const status = isOpen ? "OPEN NOW" : "CLOSED";

    const statusClass = isOpen
        ? "open-status"
        : "closed-status";

    // Display pharmacy information

    detailsContainer.innerHTML = `

        <h2>${pharmacy.name}</h2>

        <p><strong>Location:</strong> ${pharmacy.location}</p>

        <p><strong>Address:</strong> ${pharmacy.address}</p>

        <p><strong>Phone:</strong> ${pharmacy.phone}</p>

        <p>
            <strong>Operating Hours:</strong>
            ${pharmacy.opening} - ${pharmacy.closing}
        </p>

        <p class="${statusClass}">
            ${status}
        </p>

        <a href="tel:${pharmacy.phone}"
           class="details-button">
           Call Pharmacy
        </a>

    `;

}


// RUN DETAILS FUNCTION

showPharmacyDetails();

// INTERACTIVE PHARMACY MAP

function initializePharmacyMap() {

    const mapElement = document.getElementById("map");

    if (!mapElement) return;

    // Get pharmacy ID from URL
    const params = new URLSearchParams(window.location.search);
    const pharmacyId = Number(params.get("id"));

    // Find selected pharmacy
    const pharmacy = pharmacies.find(
        item => item.id === pharmacyId
    );

    if (!pharmacy) return;

    // Sample coordinates for testing
    const locations = {
        1: [5.5560, -0.1969],
        2: [6.6885, -1.6244],
        3: [5.6698, -0.0166],
        4: [5.6650, -0.1630]
    };

    const coordinates = locations[pharmacy.id];

    // Create map
    const map = L.map("map").setView(coordinates, 15);

    // Load OpenStreetMap tiles
    L.tileLayer(
        "https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png?key=cb1_5lk3_1_79c6a8b92a57947ed8e65086", {
        
            attribution: '&copy; OpenStreetMap contributors &copy; CARTO'
        }
    ).addTo(map);

    // Add pharmacy marker
    L.marker(coordinates)
        .addTo(map)
        .bindPopup(`<b>${pharmacy.name}</b><br>${pharmacy.address}`)
        .openPopup();

}

// Initialize map
initializePharmacyMap();