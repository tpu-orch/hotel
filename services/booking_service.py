from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from api_v1.crud import ACTIVE_STATUSES
from app.core.models.bookings import Booking
from app.core.models.rooms import Room
from schemas.kafka import RoomBookingCommand
from schemas.reservationStatus import ReservationStatus


class BookingRejected(ValueError):
    pass


async def find_booking(session: AsyncSession, cmd: RoomBookingCommand) -> Booking | None:
    await session.execute(text("SELECT pg_advisory_xact_lock(CAST(:id AS bigint))"), {"id": cmd.compositeBookingId})
    stmt = select(Booking).where(Booking.compositeBookingId == cmd.compositeBookingId)
    booking = await session.scalar(stmt)
    if booking is not None and (booking.roomId, booking.arrivalDate, booking.departureDate) != (
        cmd.roomId, cmd.arrivalDate, cmd.departureDate
    ):
        raise BookingRejected("Booking payload differs from the original command")
    return booking


async def reserve_room(session: AsyncSession, cmd: RoomBookingCommand) -> Booking:
    if cmd.departureDate <= cmd.arrivalDate:
        raise BookingRejected("departureDate must be later than arrivalDate")
    if cmd.roomId > 2**31 - 1:
        raise BookingRejected("Room not found")

    existing = await find_booking(session, cmd)
    if existing is not None:
        if existing.reservationStatus == ReservationStatus.CANCELLED:
            raise BookingRejected("Booking was already cancelled")
        return existing

    room = await session.scalar(select(Room).where(Room.id == cmd.roomId).with_for_update())
    if room is None:
        raise BookingRejected("Room not found")

    overlap = await session.scalar(
        select(Booking.bookingId).where(
            Booking.roomId == cmd.roomId,
            Booking.reservationStatus.in_(ACTIVE_STATUSES),
            Booking.arrivalDate < cmd.departureDate,
            Booking.departureDate > cmd.arrivalDate,
        ).limit(1)
    )
    status = ReservationStatus.REJECTED if overlap is not None else ReservationStatus.RESERVED
    booking = Booking(compositeBookingId=cmd.compositeBookingId, roomId=cmd.roomId,
                      reservationStatus=status, arrivalDate=cmd.arrivalDate, departureDate=cmd.departureDate)
    session.add(booking)
    await session.commit()
    return booking


async def cancel_room(session: AsyncSession, cmd: RoomBookingCommand) -> Booking:
    booking = await find_booking(session, cmd)
    if booking is None:
        raise BookingRejected("Booking not found")
    if booking.reservationStatus in ACTIVE_STATUSES:
        booking.reservationStatus = ReservationStatus.CANCELLED
        await session.commit()
    if booking.reservationStatus != ReservationStatus.CANCELLED:
        raise BookingRejected("Booking is not cancellable")
    return booking
