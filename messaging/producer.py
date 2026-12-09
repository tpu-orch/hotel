from aiokafka import AIOKafkaProducer

from schemas.kafka import ReservationStatusChangedPayload


TOPIC_STATUS = "hotel.reservation-status"


class EventProducer:
    def __init__(self, bootstrap_servers: str):
        self._producer = AIOKafkaProducer(bootstrap_servers=bootstrap_servers, acks="all")

    async def start(self) -> None:
        await self._producer.start()

    async def stop(self) -> None:
        await self._producer.stop()

    async def send_status(self, payload: ReservationStatusChangedPayload) -> None:
        await self._producer.send_and_wait(
            TOPIC_STATUS,
            key=str(payload.compositeBookingId).encode(),
            value=payload.model_dump_json(exclude_none=True).encode(),
        )
