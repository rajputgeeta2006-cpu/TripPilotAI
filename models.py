
from sqlalchemy import Column, Integer, String, Float, DateTime, Text
from datetime import datetime

from database import Base


class Booking(Base):

    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True, index=True)

    booking_id = Column(
        String,
        unique=True,
        index=True,
        nullable=False
    )

    passenger_name = Column(String, nullable=False)

    airline = Column(String, nullable=False)

    origin = Column(String, nullable=False)

    destination = Column(String, nullable=False)

    price = Column(Float, nullable=False)

    budget = Column(Float, default=0)

    status = Column(String, default="Confirmed")

    verified = Column(Integer, default=1)

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )
class Itinerary(Base):

    __tablename__ = "itineraries"

    id = Column(Integer, primary_key=True, index=True)

    destination = Column(String, nullable=False)

    days = Column(Integer, nullable=False)

    budget = Column(Float, nullable=False)

    interests = Column(String, default="")

    itinerary_data = Column(Text, nullable=False)

    estimated_total_cost = Column(Float, default=0)

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )