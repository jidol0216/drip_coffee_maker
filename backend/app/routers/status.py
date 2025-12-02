from fastapi import APIRouter, WebSocket
import asyncio

router = APIRouter()

@router.websocket("/status")
async def brew_status(ws: WebSocket):
    await ws.accept()
    remaining = 60  # 예시 60초 brewing

    while remaining >= 0:
        await ws.send_json({
            "status": "brewing" if remaining > 0 else "done",
            "time_left": remaining
        })
        await asyncio.sleep(1)
        remaining -= 1
