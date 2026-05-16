import os
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.v1.router import router
from app.db.session import init_db
from app.ui.router import router as ui_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Hatch Pay Mock Gateway Service", lifespan=lifespan)

app.include_router(router)
app.include_router(ui_router, prefix="/ui")

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "8083"))
    uvicorn.run(app, host="0.0.0.0", port=port)
