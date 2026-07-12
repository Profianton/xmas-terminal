import asyncio
import uuid
from collections.abc import Awaitable, Callable

from fastapi import APIRouter, Request, WebSocket, WebSocketDisconnect

from env import env
from utils import Jinja2Templates, url_for
from utils.logging import dont_log

router = APIRouter()

# prefix = "/live_reloading"

version_uuid = str(uuid.uuid4())

websocket_connections: list[WebSocket] = []

templates = Jinja2Templates(directory="templates")


@router.websocket("/ws", dependencies=[dont_log])
async def ws(websocket: WebSocket, version: str):
    await websocket.accept()
    if version != version_uuid:
        await websocket.send_text("reload")
        return
    try:
        websocket_connections.append(websocket)
        await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        websocket_connections.remove(websocket)


@router.get("/live_reloading.js", tags=["live_reloading"], dependencies=[dont_log])
def js(request: Request):
    return templates.TemplateResponse(
        request,
        "live_reloading.js",
        {
            "url": url_for(ws, version=version_uuid),
            "reload": env.live_reload,
        },
    )


reload_listeners: list[Callable[[str | None], Awaitable[None]]] = []


def reload_listener(listener: Callable[[str | None], None | Awaitable[None]]):
    async def wrapper(file: str | None):
        res = listener(file)
        if isinstance(res, Awaitable):
            await res

    reload_listeners.append(wrapper)
    return listener


@reload_listener
async def reload(_):
    global version_uuid
    version_uuid = str(uuid.uuid4())
    for websocket in websocket_connections:
        await websocket.send_text("reload")


@router.post("/reload", tags=["live_reloading"])
async def reload_endpoint(file: str | None = None):
    if not env.live_reload:
        return False

    if file is not None and file.endswith(".py"):
        return False

    await asyncio.gather(*[listener(file) for listener in reload_listeners])
