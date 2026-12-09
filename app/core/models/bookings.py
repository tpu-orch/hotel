from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, UniqueConstraint, func
from datetime import datetime

from .Base import Base

class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = (
        CheckConstraint('"departureDate" > "arrivalDate"', name="ck_bookings_dates"),
        UniqueConstraint("compositeBookingId", name="uq_bookings_composite_id"),
    )
    
    
    bookingId: Mapped[int] = mapped_column(primary_key=True)
    roomId: Mapped[int] = mapped_column(ForeignKey("rooms.id"), index=True)
    compositeBookingId: Mapped[int | None] = mapped_column(BigInteger, index=True)
    reservationStatus: Mapped[str] = mapped_column()
    arrivalDate: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    departureDate: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updatedAt: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
