from fastapi import APIRouter, WebSocket
import asyncio

router = APIRouter()

@router.websocket("/status")
async def brew_status(ws: WebSocket):
    await ws.accept()
    while True:
        # TODO: 실제 값은 ROS2에서 받아와야 함
        dummy = {"status": "brewing", "time_left": 45}  
        await ws.send_json(dummy)
        await asyncio.sleep(1)
