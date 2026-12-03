
const chatForm = document.getElementById("chat-form");
const chatInput = document.getElementById("chat-input");
const chatMessages = document.getElementById("chat-messages");
const flightResults = document.getElementById("flight-results");

// =====================================
// DISPLAY CHAT MESSAGES
// =====================================

function addMessage(text, sender) {
    const message = document.createElement("div");

    message.className = sender === "user"
        ? "message user-message"
        : "message assistant-message";

    const paragraph = document.createElement("p");
    paragraph.textContent = text;

    if (sender === "assistant") {
        const icon = document.createElement("span");
        icon.className = "message-icon";
        icon.textContent = "✦";

        const content = document.createElement("div");
        content.appendChild(paragraph);

        message.append(icon, content);
    } else {
        message.appendChild(paragraph);
    }

    chatMessages.appendChild(message);
    chatMessages.scrollTop = chatMessages.scrollHeight;

    return message;
}


// =====================================
// AI CHAT: GROQ + MCP
// =====================================

async function sendMessage(messageText) {
    const message = messageText.trim();

    if (!message) return;

    addMessage(message, "user");
    chatInput.value = "";

    const loadingMessage = addMessage(
        "Planning your journey...",
        "assistant"
    );

    try {
        const response = await fetch("/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ message })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "AI request failed");
        }

        loadingMessage.querySelector("p").textContent =
            data.reply || "I couldn't generate a response.";

    } catch (error) {
        loadingMessage.querySelector("p").textContent =
            "Sorry! Something went wrong. Please try again.";

        console.error("Chat error:", error);
    }

    chatMessages.scrollTop = chatMessages.scrollHeight;
}


chatForm.addEventListener("submit", function(event) {
    event.preventDefault();
    sendMessage(chatInput.value);
});


function quickMessage(message) {
    sendMessage(message);
}


// =====================================
// BOOK FLIGHT FUNCTION
// =====================================

async function bookFlight(flight, button) {

    const passengerName = prompt(
        "Enter passenger name:"
    );

    if (!passengerName || !passengerName.trim()) {
        alert("Please enter passenger name.");
        return;
    }

    button.disabled = true;
    button.textContent = "Booking...";

    try {

        const response = await fetch("/book-flight", {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                passenger_name: passengerName.trim(),
                airline: flight.airline,
                origin: flight.from,
                destination: flight.to
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                data.detail || "Booking failed"
            );
        }

        // Read booking details returned by MCP
        let booking = data.booking;

        if (Array.isArray(booking)) {
            booking = booking.find(item => {
                if (typeof item !== "string") return false;

                try {
                    JSON.parse(item);
                    return true;
                } catch {
                    return false;
                }
            });

            if (typeof booking === "string") {
                booking = JSON.parse(booking);
            }
        }

        const bookingId = booking?.booking_id || "Confirmed";

        button.textContent = "Booked ✓";

        alert(
            "🎉 DEMO BOOKING CONFIRMED!\n\n" +
            "Booking ID: " + bookingId + "\n" +
            "Passenger: " + passengerName + "\n" +
            "Airline: " + flight.airline + "\n" +
            "From: " + flight.from + "\n" +
            "To: " + flight.to + "\n" +
            "Status: Confirmed\n\n" +
            "This is a demo booking only."
        );

        // Display confirmation in AI assistant
        addMessage(
            "🎉 Demo booking confirmed!\n" +
            "Booking ID: " + bookingId + "\n" +
            "Passenger: " + passengerName + "\n" +
            "Airline: " + flight.airline + "\n" +
            "Route: " + flight.from + " → " + flight.to + "\n" +
            "Status: Confirmed",
            "assistant"
        );

    } catch (error) {

        alert("Booking Error: " + error.message);

        button.disabled = false;
        button.textContent = "Book Now";

        console.error("Booking error:", error);
    }
}


// =====================================
// CREATE FLIGHT RESULT CARD
// =====================================

function createFlightCard(flight) {

    const card = document.createElement("article");
    card.className = "flight-card";

    // Header
    const header = document.createElement("div");
    header.className = "flight-card-header";

    const airlineInfo = document.createElement("div");
    airlineInfo.className = "flight-airline";

    const airlineIcon = document.createElement("div");
    airlineIcon.className = "airline-icon";
    airlineIcon.textContent = "✈";

    const airlineName = document.createElement("strong");
    airlineName.textContent = flight.airline;

    airlineInfo.append(airlineIcon, airlineName);

    const demoBadge = document.createElement("span");
    demoBadge.className = "flight-badge";
    demoBadge.textContent = "DEMO FLIGHT";

    header.append(airlineInfo, demoBadge);


    // Flight Route
    const route = document.createElement("div");
    route.className = "flight-route";

    const departure = document.createElement("div");
    departure.className = "flight-city";

    const fromLabel = document.createElement("small");
    fromLabel.textContent = "FROM";

    const fromCity = document.createElement("strong");
    fromCity.textContent = flight.from;

    departure.append(fromLabel, fromCity);

    const arrow = document.createElement("div");
    arrow.className = "flight-arrow";
    arrow.textContent = "✈";

    const arrival = document.createElement("div");
    arrival.className = "flight-city flight-arrival";

    const toLabel = document.createElement("small");
    toLabel.textContent = "TO";

    const toCity = document.createElement("strong");
    toCity.textContent = flight.to;

    arrival.append(toLabel, toCity);

    route.append(departure, arrow, arrival);


    // Footer
    const footer = document.createElement("div");
    footer.className = "flight-card-footer";

    const priceInfo = document.createElement("div");

    const priceLabel = document.createElement("small");
    priceLabel.textContent = "DEMO FARE";

    const price = document.createElement("strong");
    price.className = "flight-price";

    price.textContent =
        `₹${Number(flight.price).toLocaleString("en-IN")}`;

    priceInfo.append(priceLabel, price);


    // Ask AI Button
    const askButton = document.createElement("button");

    askButton.className = "flight-ask-button";
    askButton.type = "button";
    askButton.textContent = "Ask AI ↗";

    askButton.addEventListener("click", function() {

        sendMessage(
            `Tell me more about the ${flight.airline} demo flight from ${flight.from} to ${flight.to} costing ₹${flight.price}.`
        );

        document.getElementById("assistant").scrollIntoView({
            behavior: "smooth"
        });
    });


    // Book Now Button
    const bookButton = document.createElement("button");

    bookButton.className = "flight-book-button";
    bookButton.type = "button";
    bookButton.textContent = "Book Now";

    bookButton.addEventListener("click", function() {
        bookFlight(flight, bookButton);
    });


    footer.append(priceInfo, askButton, bookButton);


    // Demo Note
    const note = document.createElement("p");

    note.className = "flight-demo-note";

    note.textContent =
        "Demo information only · No real ticket or payment";


    card.append(header, route, footer, note);

    return card;
}


// =====================================
// SEARCH FLIGHTS
// =====================================

async function searchFlights() {

    const origin =
        document.getElementById("origin").value.trim();

    const destination =
        document.getElementById("destination").value.trim();

    if (!origin || !destination) {

        flightResults.textContent =
            "Please enter both departure and destination cities.";

        return;
    }

    flightResults.replaceChildren();

    const loading = document.createElement("p");

    loading.className = "flight-loading";

    loading.textContent =
        "✈ Searching available demo flights...";

    flightResults.appendChild(loading);

    try {

        const url =
            `/flights?origin=${encodeURIComponent(origin)}&destination=${encodeURIComponent(destination)}`;

        const response = await fetch(url);

        const data = await response.json();

        if (!response.ok) {
            throw new Error("Flight search failed");
        }

        flightResults.replaceChildren();

        if (!data.flights || data.flights.length === 0) {

            flightResults.textContent =
                "No demo flights found. Try Pune to Delhi or another available route.";

            return;
        }

        const heading = document.createElement("h3");

        heading.className = "flight-results-heading";

        heading.textContent =
            `${data.flights.length} demo flight(s) found`;

        flightResults.appendChild(heading);

        data.flights.forEach(flight => {

            flightResults.appendChild(
                createFlightCard(flight)
            );

        });

    } catch (error) {

        flightResults.textContent =
            "Unable to search flights. Please check the server.";

        console.error("Flight search error:", error);
    }
}
