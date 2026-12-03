
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("TripPilot AI")

# Demo flight data
flights = [
    {
        "airline": "IndiGo",
        "from": "Pune",
        "to": "Delhi",
        "price": 4500
    },
    {
        "airline": "Air India",
        "from": "Mumbai",
        "to": "Delhi",
        "price": 5200
    },
    {
        "airline": "Akasa Air",
        "from": "Pune",
        "to": "Bangalore",
        "price": 3800
    }
]

# Demo hotel data
hotels = [
    {
        "name": "Hotel Royal Orchid",
        "city": "Pune",
        "price": 2500,
        "rating": 4.2
    },
    {
        "name": "Taj Hotel",
        "city": "Delhi",
        "price": 5500,
        "rating": 4.8
    },
    {
        "name": "Hotel Green Park",
        "city": "Mumbai",
        "price": 3000,
        "rating": 4.3
    }
]

# Demo bookings
bookings = []


@mcp.tool()
def search_flights(origin: str, destination: str) -> list:
    """Search demo flights between two cities."""

    results = [
        flight for flight in flights
        if flight["from"].lower() == origin.lower()
        and flight["to"].lower() == destination.lower()
    ]

    return results


@mcp.tool()
def search_hotels(city: str) -> list:
    """Search demo hotels in a city."""

    return [
        hotel for hotel in hotels
        if hotel["city"].lower() == city.lower()
    ]


@mcp.tool()
def book_flight(
    passenger_name: str,
    airline: str,
    origin: str,
    destination: str
) -> dict:
    """Create a simulated demo flight booking."""

    booking = {
        "booking_id": f"TP{len(bookings) + 1001}",
        "passenger_name": passenger_name,
        "airline": airline,
        "origin": origin,
        "destination": destination,
        "status": "Confirmed"
    }

    bookings.append(booking)

    return booking


@mcp.tool()
def view_bookings() -> list:
    """View all demo flight bookings."""

    return bookings


@mcp.tool()
def cancel_booking(booking_id: str) -> dict:
    """Cancel an existing demo flight booking."""

    for booking in bookings:

        if booking["booking_id"] == booking_id:

            if booking["status"] == "Cancelled":
                return {
                    "message": "Booking is already cancelled",
                    "booking": booking
                }

            booking["status"] = "Cancelled"

            return {
                "message": "Booking cancelled successfully",
                "booking": booking
            }

    return {"error": "Booking ID not found"}

@mcp.tool()
def modify_booking(
    booking_id: str,
    passenger_name: str = "",
    airline: str = "",
    origin: str = "",
    destination: str = ""
) -> dict:
    """Modify an existing confirmed demo flight booking."""

    for booking in bookings:

        if booking["booking_id"] == booking_id:

            if booking["status"] != "Confirmed":
                return {
                    "error": "Only confirmed bookings can be modified"
                }

            # Check updated flight details
            new_airline = airline or booking["airline"]
            new_origin = origin or booking["origin"]
            new_destination = destination or booking["destination"]

            flight_exists = any(
                flight["airline"].lower() == new_airline.lower()
                and flight["from"].lower() == new_origin.lower()
                and flight["to"].lower() == new_destination.lower()
                for flight in flights
            )

            if (airline or origin or destination) and not flight_exists:
                return {
                    "error": "Updated flight is not available in demo data"
                }

            # Apply changes
            if passenger_name:
                booking["passenger_name"] = passenger_name

            booking["airline"] = new_airline
            booking["origin"] = new_origin
            booking["destination"] = new_destination

            return {
                "message": "Booking modified successfully",
                "booking": booking
            }

    return {"error": "Booking ID not found"}



if __name__ == "__main__":
    mcp.run(transport="stdio")
