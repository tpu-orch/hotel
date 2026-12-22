import asyncio
import logging
import random

from aiokafka import AIOKafkaConsumer, TopicPartition
from pydantic import ValidationError

from app.core.config import settings
from app.core.db_helper import db_helper
from schemas.kafka import ReservationStatusChangedPayload, RoomBookingCommand
from schemas.reservationStatus import ReservationStatus
from services import booking_service

from .producer import EventProducer


log = logging.getLogger(__name__)
TOPIC_RESERVE = "hotel.reserve"
TOPIC_CANCEL = "hotel.cancel"


async def consume(producer: EventProducer) -> None:
    async with AIOKafkaConsumer(
        TOPIC_RESERVE, TOPIC_CANCEL, bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
        group_id="hotel-service", enable_auto_commit=False, auto_offset_reset="earliest",
    ) as consumer:
        async for msg in consumer:
            offset = {TopicPartition(msg.topic, msg.partition): msg.offset + 1}
            try:
                cmd = RoomBookingCommand.model_validate_json(msg.value)
            except ValidationError:
                log.warning("Invalid Kafka command %s:%s:%s", msg.topic, msg.partition, msg.offset)
                await consumer.commit(offset)
                continue

            operation = "reserve" if msg.topic == TOPIC_RESERVE else "cancel"
            result = ReservationStatusChangedPayload(
                compositeBookingId=cmd.compositeBookingId, roomId=cmd.roomId,
                operation=operation, reservationStatus=ReservationStatus.REJECTED,
            )
            try:
                async with db_helper.AsyncSession() as session:
                    handler = booking_service.reserve_room if operation == "reserve" else booking_service.cancel_room
                    booking = await handler(session, cmd)
                    result.bookingId = booking.bookingId
                    result.reservationStatus = ReservationStatus(booking.reservationStatus)
                    if result.reservationStatus == ReservationStatus.REJECTED:
                        result.rejectionReason = "Room is unavailable for these dates"
            except booking_service.BookingRejected as exc:
                result.rejectionReason = str(exc)
            await asyncio.sleep(random.uniform(1, 3))
            await producer.send_status(result)
            await consumer.commit(offset)


async def run_worker() -> None:
    while True:
        producer = EventProducer(settings.KAFKA_BOOTSTRAP_SERVERS)
        try:
            await producer.start()
            await consume(producer)
        except Exception:
            log.exception("Hotel Kafka worker disconnected; retrying")
        finally:
            await producer.stop()
        await asyncio.sleep(2)
