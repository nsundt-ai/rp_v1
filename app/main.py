from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import uvicorn
from pathlib import Path

from app.database import init_db
from app.api.routes import router
from app.providers.registry import LLMConfigManager


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    app.state.llm_config = LLMConfigManager(Path("data/configs/llm_config.json"))
    yield


app = FastAPI(
    title="Educational Assessment Research Platform",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "http://127.0.0.1:8501"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api/v1")


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    await websocket.send_text("connected")
    await websocket.close()


if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True) 