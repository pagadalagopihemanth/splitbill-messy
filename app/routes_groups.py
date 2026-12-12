from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from app.db import get_group, insert_group
from app.exceptions import validate_request
from app.models import group_payload

router = APIRouter()


def _require_name(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("name must be a nonblank string")
    return value


def _require_participants(value):
    if not isinstance(value, list) or not value:
        raise ValueError("participants must be a nonempty list")
    participants = [_require_name(person) for person in value]
    if len(set(participants)) != len(participants):
        raise ValueError("duplicate participant")
    return participants


def require_group(group_id):
    group = get_group(group_id)
    if group is None:
        raise HTTPException(status_code=404, detail="group not found")
    return group


@router.post("/groups")
@validate_request
def post_group(payload: dict):
    name = _require_name(payload.get("name"))
    participants = _require_participants(payload.get("participants"))
    group_id = insert_group(name, participants)
    return JSONResponse(status_code=201, content=group_payload(group_id, name, participants))


@router.get("/groups/{group_id}")
def read_group(group_id: int):
    return JSONResponse(content=require_group(group_id))
