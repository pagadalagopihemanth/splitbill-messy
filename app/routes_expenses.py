from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.currency_utils import format_amount, parse_amount
from app.db import insert_expense, list_expenses
from app.exceptions import validate_request
from app.models import expense_payload
from app.notifications import format_summary
from app.routes_groups import require_group
from app.settlement_engine import settle

router = APIRouter()


def _check_expense(payload, members):
    payer = payload.get("payer")
    if not isinstance(payer, str) or payer not in members:
        raise ValueError("payer must be a group member")
    amount = format_amount(parse_amount(payload.get("amount")))
    description = payload.get("description") or ""
    if not isinstance(description, str):
        raise ValueError("description must be a string")
    participants = payload.get("participants")
    if participants is None or participants == []:
        participants = members
    if not isinstance(participants, list):
        raise ValueError("participants must be a list")
    if any(not isinstance(person, str) or person not in members for person in participants):
        raise ValueError("participants must be group members")
    if len(set(participants)) != len(participants):
        raise ValueError("duplicate participant")
    return payer, amount, description.strip(), participants


@router.post("/groups/{group_id}/expenses")
@validate_request
def post_expense(group_id: int, payload: dict):
    group = require_group(group_id)
    payer, amount, description, participants = _check_expense(payload, group["participants"])
    expense_id = insert_expense(group_id, payer, amount, description, participants)
    return JSONResponse(
        status_code=201,
        content=expense_payload(expense_id, payer, amount, description, participants),
    )


@router.get("/groups/{group_id}/settlement")
def read_settlement(group_id: int):
    group = require_group(group_id)
    expenses = list_expenses(group_id)
    return JSONResponse(content={"transfers": settle(expenses, group["participants"])})


@router.get("/groups/{group_id}/summary")
def read_summary(group_id: int):
    group = require_group(group_id)
    transfers = settle(list_expenses(group_id), group["participants"])
    return JSONResponse(content={"summary": format_summary(group["name"], transfers)})
