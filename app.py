import asyncio
import io

import cv2
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from services import event_repository
from services.capture_store import list_captures
from services.video_monitor import monitor
from services.ollama_client import chat_stream, warmup
from services.monitoring_agent import build_agent_messages, get_agent_status
from services.schemas import ChatRequest
from services.config import AGENT_EVENT_LIMIT


@asynccontextmanager
async def lifespan(app: FastAPI):
    event_repository.init_db()
    monitor.start()
    asyncio.create_task(warmup())
    yield
    monitor.stop()


app = FastAPI(title="AgroVision AI", version="2.0.0", lifespan=lifespan)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    captures = list_captures(20)
    events = event_repository.get_recent_events(50)
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "captures": captures, "events": events},
    )

@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/camera/status")
async def camera_status():
    return monitor.get_status()


@app.get("/events")
async def list_events(limit: int = 50):
    if limit < 1 or limit > 500:
        return JSONResponse({"erro": "Limite deve estar entre 1 e 500"}, status_code=400)
    return event_repository.get_recent_events(limit)


@app.get("/agent/status")
async def agent_status():
    events = event_repository.get_recent_events(AGENT_EVENT_LIMIT)
    return get_agent_status(events)


@app.get("/frame")
async def get_frame():
    frame = monitor.get_frame()
    if frame is None:
        return JSONResponse({"erro": "não disponível"}, status_code=503)
    _, buffer = cv2.imencode(".jpg", frame)
    return StreamingResponse(io.BytesIO(buffer.tobytes()), media_type="image/jpeg")


def _mjpeg_generator():
    while True:
        frame = monitor.get_frame()
        if frame is not None:
            _, buffer = cv2.imencode(".jpg", frame)
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n"
                + buffer.tobytes()
                + b"\r\n"
            )


@app.get("/video_feed")
async def video_feed():
    return StreamingResponse(
        _mjpeg_generator(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )


@app.post("/chat")
async def chat(req: ChatRequest):
    events = event_repository.get_recent_events(AGENT_EVENT_LIMIT)
    history = [m.model_dump() for m in (req.history or [])]
    messages = build_agent_messages(req.question, history, events)

    async def stream_response():
        async for chunk in chat_stream(messages):
            yield chunk

    return StreamingResponse(stream_response(), media_type="text/plain; charset=utf-8")