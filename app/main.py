"""FairPlay HTTP API with a small in-memory repository."""

from datetime import datetime
import os
import uuid

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from .chat_parser import ChatParser
from .team import ProjectClosedError, Team


app = FastAPI(title="FairPlay")
rooms: dict[str, dict] = {}


def _llm_response(_: str) -> str:
    # The parser's own two-attempt fallback remains the safe default when no
    # configured provider is available. A real provider can be injected here.
    if not os.getenv("OPENAI_API_KEY"):
        return "not json"
    return "not json"


chat_parser = ChatParser(llm=_llm_response)


class RoomCreate(BaseModel):
    name: str
    final_deadline: datetime


class ChatUpload(BaseModel):
    text: str


class Submission(BaseModel):
    member: str
    text: str
    rr_id: str | None = None
    peer_feedback: dict | None = None


class EvaluatorAdapter:
    def dashboard(self, submissions: list[dict]) -> list[dict]:
        members = {}
        for item in submissions:
            member = item["member"]
            members.setdefault(member, {"score": 0, "status": "정상"})
            members[member]["score"] = 80
        return [
            {"member": member, "score": data["score"], "status": data["status"]}
            for member, data in members.items()
        ]


evaluator = EvaluatorAdapter()


def _team(room: dict) -> Team:
    return Team(status=room["status"], final_deadline=room["final_deadline"])


@app.get("/")
def index():
    return FileResponse("static/index.html")


@app.post("/api/rooms", status_code=201)
def create_room(request: RoomCreate):
    room_id = str(uuid.uuid4())
    code = Team.generate_invite_code()
    rooms[room_id] = {
        "id": room_id,
        "name": request.name,
        "final_deadline": request.final_deadline,
        "status": "OPEN",
        "invite_code": code,
        "submissions": [],
        "chat": None,
    }
    return {"room_id": room_id, "invite_code": code}


@app.post("/api/rooms/{room_id}/chat")
def upload_chat(room_id: str, request: ChatUpload):
    room = _get_room(room_id)
    try:
        _team(room)._ensure_open(datetime.now())
    except ProjectClosedError as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    result = chat_parser.parse(request.text)
    room["chat"] = result
    return result


@app.post("/api/rooms/{room_id}/submissions", status_code=201)
def add_submission(room_id: str, request: Submission):
    room = _get_room(room_id)
    try:
        _team(room)._ensure_open(datetime.now())
    except ProjectClosedError as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    item = request.dict()
    room["submissions"].append(item)
    return item


@app.get("/api/rooms/{room_id}/dashboard")
def dashboard(room_id: str):
    room = _get_room(room_id)
    return {"members": evaluator.dashboard(room["submissions"])}


@app.post("/api/rooms/{room_id}/close")
def close_room(room_id: str):
    room = _get_room(room_id)
    room["status"] = "CLOSED"
    return {"room_id": room_id, "status": "CLOSED"}


def _get_room(room_id: str) -> dict:
    room = rooms.get(room_id)
    if room is None:
        raise HTTPException(status_code=404, detail="room not found")
    return room
