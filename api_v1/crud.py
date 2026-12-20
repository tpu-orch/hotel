from datetime import date, datetime

from sqlalchemy import Date, DateTime, column, func, select, values
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.models.bookings import Booking
from app.core.models.hotels import Hotel
from app.core.models.rooms import Room
from app.core.rules import ACTIVE_STATUSES


async def search_cities(session: AsyncSession, query: str | None) -> list[str]:
    stmt = select(Hotel.city).distinct().order_by(Hotel.city)
    if query:
        stmt = stmt.where(Hotel.city.ilike(f"%{query}%"))
    return list(await session.scalars(stmt))



async def search_hotels(session: AsyncSession, city: str) -> list[Hotel]:
    stmt = (
        select(Hotel)
        .where(func.lower(Hotel.city) == city.lower())
        .order_by(Hotel.id)
    )
    return list(await session.scalars(stmt))



def available_rooms(hotel_id, arrival, departure, guests):
    overlapping = select(Booking.bookingId).where(
        Booking.roomId == Room.id,
        Booking.reservationStatus.in_(ACTIVE_STATUSES),
        Booking.arrivalDate < departure,
        Booking.departureDate > arrival,
    ).correlate_except(Booking)
    return select(Room).where(
        Room.hotelId == hotel_id,
        Room.guestsCount >= guests,
        ~overlapping.exists(),
    )


async def search_available_rooms(
    session: AsyncSession, hotel_id: int, arrival: datetime, departure: datetime, guests: int,
) -> list[Room]:
    stmt = available_rooms(hotel_id, arrival, departure, guests).order_by(Room.pricePerNight)
    return list(await session.scalars(stmt))


async def search_available_dates(
    session: AsyncSession, hotel_id: int, windows: list[tuple[date, datetime, datetime]], guests: int,
) -> list[date]:
    if not windows:
        return []
    periods = values(
        column("day", Date),
        column("arrival", DateTime(timezone=True)),
        column("departure", DateTime(timezone=True)),
        name="periods",
    ).data(windows).cte()
    room_exists = available_rooms(
        hotel_id, periods.c.arrival, periods.c.departure, guests,
    ).correlate(periods).exists()
    return list(await session.scalars(
        select(periods.c.day).where(room_exists).order_by(periods.c.day)
    ))



async def get_hotel(session: AsyncSession, hotel_id: int) -> Hotel | None:
    return await session.get(Hotel, hotel_id)



async def get_booking_status(session: AsyncSession, bookingId: int) -> Booking | None:
    return await session.get(Booking, bookingId)
