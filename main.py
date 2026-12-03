
import os
import sys
import json
from database import Base, engine, SessionLocal
import models
from models import Booking, Itinerary
from pathlib import Path
from contextlib import AsyncExitStack, asynccontextmanager

from dotenv import load_dotenv
from groq import AsyncGroq

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


# =====================================
# ENVIRONMENT VARIABLES
# =====================================

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY is missing. Check your .env file.")

client = AsyncGroq(api_key=api_key)


# =====================================
# DEMO FLIGHT DATA
# =====================================

DEMO_FLIGHTS = [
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


# =====================================
# MCP SERVER CONNECTION
# =====================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    Base.metadata.create_all(bind=engine)

    async with AsyncExitStack() as stack:

        server_params = StdioServerParameters(
            command=sys.executable,
            args=[str(BASE_DIR / "mcp_server.py")],
            cwd=str(BASE_DIR)
        )

        read, write = await stack.enter_async_context(
            stdio_client(server_params)
        )

        session = await stack.enter_async_context(
            ClientSession(read, write)
        )

        await session.initialize()

        app.state.mcp_session = session

        print("TripPilot AI MCP Server Connected!")

        yield



# =====================================
# FASTAPI APP
# =====================================

app = FastAPI(
    title="TripPilot AI",
    description="AI Powered Travel Assistant",
    version="2.0",
    lifespan=lifespan
)


# =====================================
# FRONTEND
# =====================================

app.mount(
    "/static",
    StaticFiles(directory=BASE_DIR / "static"),
    name="static"
)


@app.get("/")
def home():
    return FileResponse(BASE_DIR / "static" / "index.html")


# =====================================
# REQUEST MODELS
# =====================================

class ChatRequest(BaseModel):
    message: str


class ItineraryRequest(BaseModel):
    destination: str = Field(min_length=1, max_length=100)
    days: int = Field(ge=1, le=14)
    budget: float = Field(gt=0, le=10000000)
    interests: str = Field(default="", max_length=500)
    itinerary_text: str = Field(default="", max_length=20000)
    estimated_total_cost: float = Field(default=0, ge=0)

class BookingRequest(BaseModel):
    passenger_name: str = Field(min_length=1)
    airline: str = Field(min_length=1)
    origin: str = Field(min_length=1)
    destination: str = Field(min_length=1)
    budget: float = Field(default=0, ge=0)


class ModifyBookingRequest(BaseModel):
    booking_id: str = Field(min_length=1)
    passenger_name: str = ""
    airline: str = ""
    origin: str = ""
    destination: str = ""


class CancelBookingRequest(BaseModel):
    booking_id: str = Field(min_length=1)


# =====================================
# MCP HELPER
# =====================================

async def call_mcp_tool(tool_name: str, arguments: dict = None):

    session = app.state.mcp_session

    result = await session.call_tool(
        tool_name,
        arguments=arguments or {}
    )

    if result.isError:
        raise HTTPException(
            status_code=500,
            detail=f"MCP tool {tool_name} failed."
        )

    response = []

    for item in result.content:
        if hasattr(item, "text"):
            try:
                response.append(json.loads(item.text))
            except (json.JSONDecodeError, TypeError):
                response.append(item.text)

    return response


# =====================================
# FLIGHT SEARCH
# =====================================

@app.get("/flights")
def search_flights(origin: str, destination: str):

    results = [
        flight for flight in DEMO_FLIGHTS
        if flight["from"].lower() == origin.lower()
        and flight["to"].lower() == destination.lower()
    ]

    return {
        "status": "success",
        "flights": results
    }


# =====================================
# BOOK FLIGHT
# =====================================


# =====================================
# DEMO FLIGHT BOOKING + SQLITE DATABASE
# =====================================

@app.post("/book-flight")
async def book_flight(request: BookingRequest):

    db = SessionLocal()

    try:

        passenger_name = request.passenger_name.strip()
        airline = request.airline.strip()
        origin = request.origin.strip()
        destination = request.destination.strip()

        if not all([
            passenger_name,
            airline,
            origin,
            destination
        ]):
            raise HTTPException(
                status_code=400,
                detail="All booking fields are required."
            )

        # Find flight and price
        matching_flight = next(
            (
                flight for flight in DEMO_FLIGHTS
                if flight["airline"].lower() == airline.lower()
                and flight["from"].lower() == origin.lower()
                and flight["to"].lower() == destination.lower()
            ),
            None
        )

        if not matching_flight:
            raise HTTPException(
                status_code=404,
                detail="Flight not found."
            )

        price = matching_flight["price"]

        if request.budget > 0 and price > request.budget:
            raise HTTPException(
                status_code=400,
                detail="Flight price exceeds your budget."
            )

        # Create booking through MCP
        result = await call_mcp_tool(
            "book_flight",
            {
                "passenger_name": passenger_name,
                "airline": airline,
                "origin": origin,
                "destination": destination
            }
        )

        # Extract booking information
        booking_data = next(
            (
                item for item in result
                if isinstance(item, dict)
                and "booking_id" in item
            ),
            None
        )

        if not booking_data:
            raise HTTPException(
                status_code=500,
                detail="Booking information was not returned by MCP."
            )

        # Save booking in SQLite
        new_booking = models.Booking(
            booking_id=booking_data["booking_id"],
            passenger_name=passenger_name,
            airline=airline,
            origin=origin,
            destination=destination,
            price=price,
            budget=request.budget,
            status=booking_data.get("status", "Confirmed"),
            verified=1
        )

        db.add(new_booking)
        db.commit()
        db.refresh(new_booking)

        return {
            "status": "success",
            "message": "Demo booking saved in SQLite database!",
            "booking": {
                "booking_id": new_booking.booking_id,
                "passenger_name": new_booking.passenger_name,
                "airline": new_booking.airline,
                "origin": new_booking.origin,
                "destination": new_booking.destination,
                "price": new_booking.price,
                "budget": new_booking.budget,
                "status": new_booking.status,
                "verified": bool(new_booking.verified)
            }
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

    finally:
        db.close()


# =====================================
# MODIFY BOOKING
# ====================================

@app.post("/modify-booking")
def modify_booking(request: ModifyBookingRequest):

    db = SessionLocal()

    try:
        booking = db.query(models.Booking).filter(
            models.Booking.booking_id == request.booking_id.strip()
        ).first()

        if not booking:
            raise HTTPException(
                status_code=404,
                detail="Booking ID not found"
            )

        if booking.status != "Confirmed":
            raise HTTPException(
                status_code=400,
                detail="Only confirmed bookings can be modified"
            )

        new_airline = request.airline.strip() or booking.airline
        new_origin = request.origin.strip() or booking.origin
        new_destination = request.destination.strip() or booking.destination

        # Check flight availability
        flight = next(
            (
                f for f in DEMO_FLIGHTS
                if f["airline"].lower() == new_airline.lower()
                and f["from"].lower() == new_origin.lower()
                and f["to"].lower() == new_destination.lower()
            ),
            None
        )

        if (
            request.airline.strip()
            or request.origin.strip()
            or request.destination.strip()
        ):
            if not flight:
                raise HTTPException(
                    status_code=400,
                    detail="Updated flight is not available in demo data"
                )

            if booking.budget > 0 and flight["price"] > booking.budget:
                raise HTTPException(
                    status_code=400,
                    detail="Updated flight exceeds your budget"
                )

            booking.price = flight["price"]

        if request.passenger_name.strip():
            booking.passenger_name = request.passenger_name.strip()

        booking.airline = new_airline
        booking.origin = new_origin
        booking.destination = new_destination

        db.commit()
        db.refresh(booking)

        return {
            "status": "success",
            "message": "Booking modified and saved in SQLite database!",
            "booking": {
                "booking_id": booking.booking_id,
                "passenger_name": booking.passenger_name,
                "airline": booking.airline,
                "origin": booking.origin,
                "destination": booking.destination,
                "price": booking.price,
                "budget": booking.budget,
                "status": booking.status,
                "verified": bool(booking.verified)
            }
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        db.close()



# =====================================
# CANCEL BOOKING
# =====================================


@app.post("/cancel-booking")
def cancel_booking(request: CancelBookingRequest):

    db = SessionLocal()

    try:
        booking = db.query(models.Booking).filter(
            models.Booking.booking_id == request.booking_id.strip()
        ).first()

        if not booking:
            raise HTTPException(
                status_code=404,
                detail="Booking ID not found"
            )

        if booking.status == "Cancelled":
            raise HTTPException(
                status_code=400,
                detail="Booking is already cancelled"
            )

        booking.status = "Cancelled"

        db.commit()
        db.refresh(booking)

        return {
            "status": "success",
            "message": "Booking cancelled and saved in SQLite database!",
            "booking": {
                "booking_id": booking.booking_id,
                "passenger_name": booking.passenger_name,
                "airline": booking.airline,
                "origin": booking.origin,
                "destination": booking.destination,
                "price": booking.price,
                "budget": booking.budget,
                "status": booking.status,
                "verified": bool(booking.verified)
            }
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        db.close()


# =====================================
# VIEW BOOKINGS
# =====================================

@app.get("/bookings")
def view_bookings():
    db = SessionLocal()

    try:
        bookings = (
            db.query(models.Booking)
            .order_by(models.Booking.id.desc())
            .all()
        )

        return {
            "status": "success",
            "bookings": [
                {
                    "booking_id": booking.booking_id,
                    "passenger_name": booking.passenger_name,
                    "airline": booking.airline,
                    "origin": booking.origin,
                    "destination": booking.destination,
                    "price": booking.price,
                    "budget": booking.budget,
                    "status": booking.status,
                    "verified": bool(booking.verified)
                }
                for booking in bookings
            ]
        }

    finally:
        db.close()


# =====================================
# VERIFY BOOKING
# =====================================


@app.get("/verify-booking/{booking_id}")
def verify_booking(booking_id: str):

    db = SessionLocal()

    try:
        booking = db.query(models.Booking).filter(
            models.Booking.booking_id == booking_id.strip()
        ).first()

        if not booking:
            raise HTTPException(
                status_code=404,
                detail="Booking not found."
            )

        return {
            "status": "success",
            "verified": bool(booking.verified),
            "booking": {
                "booking_id": booking.booking_id,
                "passenger_name": booking.passenger_name,
                "airline": booking.airline,
                "origin": booking.origin,
                "destination": booking.destination,
                "price": booking.price,
                "budget": booking.budget,
                "status": booking.status,
                "verified": bool(booking.verified)
            }
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

    finally:
        db.close()

# =====================================
# BUDGET SUMMARY
# =====================================


@app.get("/budget-summary")
def budget_summary(budget: float = 0):

    db = SessionLocal()

    try:
        confirmed_bookings = db.query(models.Booking).filter(
            models.Booking.status == "Confirmed"
        ).all()

        total_spent = sum(
            booking.price for booking in confirmed_bookings
        )

        return {
            "status": "success",
            "currency": "INR",
            "total_confirmed_bookings": len(confirmed_bookings),
            "total_spent": total_spent,
            "budget": budget,
            "remaining_budget": (
                budget - total_spent if budget > 0 else None
            )
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

    finally:
        db.close()


# =====================================
# GROQ AI + MCP CHAT
# =====================================

@app.post("/chat")
async def chat(request: ChatRequest):

    try:

        session = app.state.mcp_session

        mcp_tools = await session.list_tools()

        allowed_tools = {
            "search_flights",
            "search_hotels",
            "view_bookings"
        }

        groq_tools = []

        for tool in mcp_tools.tools:

            if tool.name not in allowed_tools:
                continue

            groq_tools.append({
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description or "",
                    "parameters": tool.inputSchema
                }
            })

        messages = [
            {
                "role": "system",
                "content": (
                    "You are TripPilot AI, a friendly travel assistant. "
                    "Reply in the same language as the user. "
                    "Support Marathi, Hindi and English. "
                    "Use tools for flight search, hotel search and viewing bookings. "
                    "Only report information returned by tools. "
                    "All travel and booking data is DEMO data. "
                    "Never claim a real ticket, hotel or payment exists. "
                    "Booking modification and cancellation are not enabled through chat. "
                    "Never claim that you booked, modified or cancelled anything."
                )
            },
            {
                "role": "user",
                "content": request.message
            }
        ]

        tools_used = []

        for _ in range(5):

            response = await client.chat.completions.create(
                model="openai/gpt-oss-20b",
                messages=messages,
                tools=groq_tools,
                tool_choice="auto"
            )

            assistant_message = response.choices[0].message

            if not assistant_message.tool_calls:

                return {
                    "reply": assistant_message.content or "",
                    "tools_used": tools_used,
                    "status": "success"
                }

            messages.append({
                "role": "assistant",
                "content": assistant_message.content,
                "tool_calls": [
                    tool_call.model_dump()
                    for tool_call in assistant_message.tool_calls
                ]
            })

            for tool_call in assistant_message.tool_calls:

                tool_name = tool_call.function.name

                tool_args = json.loads(
                    tool_call.function.arguments
                )

                if tool_name not in allowed_tools:

                    tool_output = {
                        "error": "This tool is not enabled."
                    }

                else:

                    result = await session.call_tool(
                        tool_name,
                        arguments=tool_args
                    )

                    if result.isError:
                        tool_output = {
                            "error": "MCP tool execution failed."
                        }
                    else:
                        tool_output = [
                            item.text if hasattr(item, "text")
                            else str(item)
                            for item in result.content
                        ]

                    tools_used.append(tool_name)

                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "name": tool_name,
                    "content": json.dumps(
                        tool_output,
                        ensure_ascii=False
                    )
                })

        return {
            "reply": "I could not complete that request. Please try again.",
            "tools_used": tools_used,
            "status": "incomplete"
        }

    except Exception as e:

        raise HTTPException(
            status_code=502,
            detail=f"AI or MCP service error: {str(e)}"
        )

# =====================================
# AI TRAVEL ITINERARY PLANNER
# =====================================

@app.post("/plan-itinerary")
async def plan_itinerary(request: ItineraryRequest):
    destination = request.destination.strip()
    interests = request.interests.strip()

    if not destination:
        raise HTTPException(
            status_code=400,
            detail="Destination is required."
        )

    prompt = f"""
Create a practical {request.days}-day travel itinerary for {destination}.
Total user budget: INR {request.budget:.2f}.
Interests/preferences: {interests if interests else "General sightseeing, local food and culture"}.

Return ONLY valid JSON, without markdown fences, using exactly this structure:
{{
  "destination": "{destination}",
  "duration_days": {request.days},
  "currency": "INR",
  "days": [
    {{
      "day": 1,
      "title": "Short theme for the day",
      "activities": [
        {{
          "time": "Morning",
          "activity": "Activity description",
          "estimated_cost": 0
        }}
      ]
    }}
  ],
  "estimated_total_cost": 0,
  "budget_note": "Explain whether the estimated plan appears within the supplied budget and mention that costs are approximate."
}}

Requirements:
- Include exactly {request.days} day entries.
- Keep the estimated costs realistic and ensure the sum is consistent with estimated_total_cost.
- Consider transport, food and sightseeing in the estimate where possible.
- Do not claim live prices, current opening hours, availability, reservations or bookings.
- Clearly state that all costs are approximate estimates and should be checked before travel.
- Reply using the same language as the user's language when possible; otherwise use simple English.
- Do not invent exact opening hours or ticket prices as confirmed facts.
"""

    try:
        response = await client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are TripPilot AI, a careful travel itinerary planner. "
                        "Generate useful day-wise plans. All suggestions and costs "
                        "are estimates only. Never claim that a reservation, ticket "
                        "or payment has been made."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.4,
            max_tokens=3000
        )

        plan_text = response.choices[0].message.content or ""

        # Parse JSON when the model returns valid JSON.
        cleaned_text = plan_text.strip()
        if cleaned_text.startswith("```"):
            cleaned_text = cleaned_text.split("\n", 1)[-1]
            if cleaned_text.endswith("```"):
                cleaned_text = cleaned_text[:-3].strip()

        try:
            plan = json.loads(cleaned_text)
        except json.JSONDecodeError:
            # Keep the response usable even if the model returns plain text.
            plan = {"plan": plan_text}

        return {
            "status": "success",
            "message": "AI itinerary generated. Costs are estimates only.",
            "itinerary": plan
        }

    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=f"AI itinerary generation failed: {str(e)}"
        )


# =====================================
# SAVE ITINERARY
# =====================================

@app.post("/save-itinerary")
async def save_itinerary(request: ItineraryRequest):

    destination = request.destination.strip()
    interests = request.interests.strip()

    if not destination:
        raise HTTPException(
            status_code=400,
            detail="Destination is required."
        )

    db = SessionLocal()

    try:
        trip_data = {
            "destination": destination,
            "duration_days": request.days,
            "interests": interests,
            "itinerary": request.itinerary_text,
            "estimated_total_cost": request.estimated_total_cost
        }

        trip = Itinerary(
            destination=destination,
            days=request.days,
            budget=request.budget,
            interests=interests,
            itinerary_data=json.dumps(trip_data),
            estimated_total_cost=request.estimated_total_cost
        )

        db.add(trip)
        db.commit()
        db.refresh(trip)

        return {
            "status": "success",
            "message": "Complete itinerary saved successfully!",
            "trip_id": trip.id,
            "estimated_total_cost": trip.estimated_total_cost
        }

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

    finally:
        db.close()

# =====================================
# MY TRIPS
# =====================================

@app.get("/my-trips")
async def get_my_trips():

    db = SessionLocal()

    try:
        trips = (
            db.query(Itinerary)
            .order_by(Itinerary.created_at.desc())
            .all()
        )

        return {
            "status": "success",
            "total_trips": len(trips),
            "trips": [
                {
                    "id": trip.id,
                    "destination": trip.destination,
                    "days": trip.days,
                    "budget": trip.budget,
                    "interests": trip.interests,
                    "estimated_total_cost": trip.estimated_total_cost,
                    "itinerary": json.loads(trip.itinerary_data),
                    "itinerary_text": json.loads(trip.itinerary_data).get("itinerary", ""),
                    "created_at": (
                        trip.created_at.isoformat()
                        if trip.created_at else None
                    )
                }
                for trip in trips
            ]
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

    finally:
        db.close()

@app.delete("/delete-trip/{trip_id}")
async def delete_trip(trip_id: int):

    db = SessionLocal()

    try:
        trip = db.query(Itinerary).filter(
            Itinerary.id == trip_id
        ).first()

        if not trip:
            raise HTTPException(
                status_code=404,
                detail="Trip not found."
            )

        db.delete(trip)
        db.commit()

        return {
            "status": "success",
            "message": "Trip deleted successfully!",
            "trip_id": trip_id
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

    finally:
        db.close()

@app.get("/my-bookings")
async def get_my_bookings():

    db = SessionLocal()

    try:
        bookings = (
            db.query(Booking)
            .order_by(Booking.created_at.desc())
            .all()
        )

        return {
            "status": "success",
            "total_bookings": len(bookings),
            "bookings": [
                {
                    "id": booking.id,
                    "booking_id": booking.booking_id,
                    "passenger_name": booking.passenger_name,
                    "airline": booking.airline,
                    "origin": booking.origin,
                    "destination": booking.destination,
                    "price": booking.price,
                    "budget": booking.budget,
                    "status": booking.status,
                    "verified": bool(booking.verified),
                    "created_at": (
                        booking.created_at.isoformat()
                        if booking.created_at else None
                    )
                }
                for booking in bookings
            ]
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

    finally:
        db.close()


