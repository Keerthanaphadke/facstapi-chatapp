from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import os
from typing import Dict, List

app = FastAPI()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")

@app.get("/")
async def get():
    return FileResponse(os.path.join(BASE_DIR, "static", "index.html"))

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
        self.messages: List[dict] = []

    async def connect(self, websocket: WebSocket, username: str):
        await websocket.accept()
        self.active_connections[username] = websocket
        # Send old messages to new user
        for msg in self.messages:
            await websocket.send_json(msg)

    def disconnect(self, username: str):
        self.active_connections.pop(username, None)

    async def broadcast(self, message: dict):
        self.messages.append(message)
        for connection in self.active_connections.values():
            await connection.send_json(message)

manager = ConnectionManager()

@app.websocket("/ws/{username}")
async def websocket_endpoint(websocket: WebSocket, username: str):
    await manager.connect(websocket, username)
    try:
        while True:
            data = await websocket.receive_text()
            import json
            data = json.loads(data)

            if data.get("type") == "message":
                msg = {
                    "type": "message",
                    "from": username,
                    "text": data["text"],
                    "read_by": [username]
                }
                await manager.broadcast(msg)

    except WebSocketDisconnect:
        manager.disconnect(username)
