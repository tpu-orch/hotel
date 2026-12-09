import asyncio
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI

from api_v1 import router as api_v1_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from messaging.consumer import run_worker


@asynccontextmanager
async def lifespan(_: FastAPI):
    task = asyncio.create_task(run_worker()) if settings.KAFKA_ENABLED else None
    try:
        yield
    finally:
        if task is not None:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task


app = FastAPI(title="Сервис отелей", version="1.0.0", lifespan=lifespan)
register_exception_handlers(app)
app.include_router(api_v1_router)
