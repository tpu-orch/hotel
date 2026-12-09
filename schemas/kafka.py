from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, Field

from .reservationStatus import ReservationStatus


Id = Annotated[int, Field(strict=True, gt=0, le=2**63 - 1)]


class RoomBookingCommand(BaseModel):
    compositeBookingId: Id
    roomId: Id
    arrivalDate: AwareDatetime
    departureDate: AwareDatetime


class ReservationStatusChangedPayload(BaseModel):
    compositeBookingId: Id
    bookingId: Id | None = None
    roomId: Id
    reservationStatus: ReservationStatus
    operation: Literal["reserve", "cancel"]
    rejectionReason: str | None = None
