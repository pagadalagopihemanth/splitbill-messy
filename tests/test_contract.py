import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", str(tmp_path / "test.db"))
    with TestClient(create_app()) as test_client:
        yield test_client


@pytest.fixture
def group_url(client):
    group = client.post("/groups", json={"name": "Asha's dinner", "participants": ["Asha", "Dev", "O'Brien"]})
    assert group.status_code == 201
    url = f"/groups/{group.json()['id']}"
    assert client.get(url).json() == group.json()
    return url


@pytest.mark.parametrize("participants", [None, [], ["Dev", "O'Brien", "Asha"]])
def test_settlement_respects_participant_order(client, group_url, participants):
    expense = {"payer": "Asha", "amount": "100.00", "description": "O'Brien's dinner"}
    if participants is not None:
        expense["participants"] = participants
    result = client.post(f"{group_url}/expenses", json=expense)
    assert result.status_code == 201
    assert result.json()["description"] == expense["description"]

    transfers = client.get(f"{group_url}/settlement").json()["transfers"]
    expected_dev = "34.00" if participants else "33.00"
    assert {item["from"]: (item["to"], item["amount"]) for item in transfers} == {
        "Dev": ("Asha", expected_dev),
        "O'Brien": ("Asha", "33.00"),
    }
    assert "O'Brien pays Asha Rs 33.00" in client.get(f"{group_url}/summary").json()["summary"]


def test_paying_only_for_yourself(client, group_url):
    expense = {"payer": "O'Brien", "amount": "12.75", "participants": ["O'Brien"]}
    assert client.post(f"{group_url}/expenses", json=expense).status_code == 201
    assert client.get(f"{group_url}/settlement").json() == {"transfers": []}
    assert client.get(f"{group_url}/summary").json() == {"summary": "Asha's dinner is settled"}


@pytest.mark.parametrize(
    "changes",
    [
        {"amount": None}, {"amount": "NaN"}, {"amount": "0.00"}, {"amount": "-1.00"},
        {"amount": "1.0"}, {"amount": 1}, {"payer": "Unknown"},
        {"participants": ["Unknown"]}, {"participants": ["Dev", "Dev"]},
        {"participants": "Dev"}, {"description": ["dinner"]},
    ],
)
def test_invalid_expense_is_rejected(client, group_url, changes):
    expense = {"payer": "Asha", "amount": "100.00", **changes}
    assert client.post(f"{group_url}/expenses", json=expense).status_code in (400, 422)
    assert client.get(f"{group_url}/settlement").json() == {"transfers": []}


@pytest.mark.parametrize(
    "name, participants",
    [(" ", ["Asha"]), ("Dinner", [" "]), ("Dinner", []), ("Dinner", ["Asha", "Asha"])],
)
def test_invalid_group_is_rejected(client, name, participants):
    result = client.post("/groups", json={"name": name, "participants": participants})
    assert result.status_code in (400, 422)


def test_missing_group_returns_404(client):
    assert client.get("/groups/999").status_code == 404
    assert client.get("/groups/999/settlement").status_code == 404
    assert client.get("/groups/999/summary").status_code == 404
    expense = {"payer": "Asha", "amount": "100.00"}
    assert client.post("/groups/999/expenses", json=expense).status_code == 404


def test_multiple_expenses_net_balances_and_keep_fractional_rupee(client, group_url):
    for expense in [
        {"payer": "Asha", "amount": "10.25", "participants": ["Dev", "O'Brien"]},
        {"payer": "Dev", "amount": "5.00", "participants": ["Asha"]},
    ]:
        assert client.post(f"{group_url}/expenses", json=expense).status_code == 201
    assert client.get(f"{group_url}/settlement").json() == {
        "transfers": [
            {"from": "Dev", "to": "Asha", "amount": "0.25"},
            {"from": "O'Brien", "to": "Asha", "amount": "5.00"},
        ],
    }
