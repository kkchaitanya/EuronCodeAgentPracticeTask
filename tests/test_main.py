import pytest
from fastapi.testclient import TestClient
from app.main import app, history

client = TestClient(app)


def _clear_history():
    while history:
        history.clear()


@pytest.fixture(autouse=True)
def reset_history():
    _clear_history()
    yield
    _clear_history()


# ---------- /health ----------

def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


# ---------- /add ----------

def test_add():
    resp = client.post("/add", json={"a": 2, "b": 3})
    assert resp.status_code == 200
    assert resp.json()["result"] == 5.0


def test_add_floats():
    resp = client.post("/add", json={"a": 1.5, "b": 2.5})
    assert resp.status_code == 200
    assert resp.json()["result"] == 4.0


def test_add_negative():
    resp = client.post("/add", json={"a": -1, "b": -2})
    assert resp.status_code == 200
    assert resp.json()["result"] == -3.0


def test_add_non_number():
    resp = client.post("/add", json={"a": "hello", "b": 3})
    assert resp.status_code == 422


# ---------- /subtract ----------

def test_subtract():
    resp = client.post("/subtract", json={"a": 10, "b": 3})
    assert resp.status_code == 200
    assert resp.json()["result"] == 7.0


def test_subtract_negative_result():
    resp = client.post("/subtract", json={"a": 1, "b": 5})
    assert resp.status_code == 200
    assert resp.json()["result"] == -4.0


# ---------- /multiply ----------

def test_multiply():
    resp = client.post("/multiply", json={"a": 4, "b": 5})
    assert resp.status_code == 200
    assert resp.json()["result"] == 20.0


def test_multiply_by_zero():
    resp = client.post("/multiply", json={"a": 100, "b": 0})
    assert resp.status_code == 200
    assert resp.json()["result"] == 0.0


# ---------- /divide ----------

def test_divide():
    resp = client.post("/divide", json={"a": 10, "b": 2})
    assert resp.status_code == 200
    assert resp.json()["result"] == 5.0


def test_divide_by_zero():
    resp = client.post("/divide", json={"a": 10, "b": 0})
    assert resp.status_code == 400
    assert "Division by zero" in resp.json()["detail"]


def test_divide_non_integer():
    resp = client.post("/divide", json={"a": 7, "b": 3})
    assert resp.status_code == 200
    assert abs(resp.json()["result"] - 7 / 3) < 1e-9


# ---------- /power ----------

def test_power():
    resp = client.post("/power", json={"a": 2, "b": 10})
    assert resp.status_code == 200
    assert resp.json()["result"] == 1024.0


def test_power_zero():
    resp = client.post("/power", json={"a": 5, "b": 0})
    assert resp.status_code == 200
    assert resp.json()["result"] == 1.0


def test_power_fractional():
    resp = client.post("/power", json={"a": 9, "b": 0.5})
    assert resp.status_code == 200
    assert resp.json()["result"] == 3.0


# ---------- /calculate ----------

def test_calculate_simple_add():
    resp = client.post("/calculate", json={"expression": "2 + 3"})
    assert resp.status_code == 200
    assert resp.json()["result"] == 5.0


def test_calculate_order_of_operations():
    resp = client.post("/calculate", json={"expression": "2 + 3 * 4"})
    assert resp.status_code == 200
    assert resp.json()["result"] == 14.0


def test_calculate_parentheses():
    resp = client.post("/calculate", json={"expression": "(2 + 3) * 4"})
    assert resp.status_code == 200
    assert resp.json()["result"] == 20.0


def test_calculate_power():
    resp = client.post("/calculate", json={"expression": "2 ^ 8"})
    assert resp.status_code == 200
    assert resp.json()["result"] == 256.0


def test_calculate_division_by_zero():
    resp = client.post("/calculate", json={"expression": "5 / 0"})
    assert resp.status_code == 400
    assert "Division by zero" in resp.json()["detail"]


def test_calculate_empty():
    resp = client.post("/calculate", json={"expression": ""})
    assert resp.status_code == 422


def test_calculate_invalid_chars():
    resp = client.post("/calculate", json={"expression": "2 + abc"})
    assert resp.status_code == 400


def test_calculate_complex():
    resp = client.post("/calculate", json={"expression": "10 + 2 * 6 - 4"})
    assert resp.status_code == 200
    assert resp.json()["result"] == 18.0


def test_calculate_unary_minus():
    resp = client.post("/calculate", json={"expression": "-3 + 5"})
    assert resp.status_code == 200
    assert resp.json()["result"] == 2.0


# ---------- /history ----------

def test_history_empty():
    resp = client.get("/history")
    assert resp.status_code == 200
    assert resp.json() == []


def test_history_grows():
    client.post("/add", json={"a": 1, "b": 2})
    client.post("/subtract", json={"a": 10, "b": 3})
    resp = client.get("/history")
    entries = resp.json()
    assert len(entries) == 2
    assert entries[0]["result"] == 3.0
    assert entries[1]["result"] == 7.0


def test_history_capped_at_20():
    for i in range(25):
        client.post("/add", json={"a": i, "b": 1})
    resp = client.get("/history")
    assert len(resp.json()) == 20


def test_history_records_error():
    client.post("/divide", json={"a": 1, "b": 0})
    resp = client.get("/history")
    entries = resp.json()
    assert len(entries) == 1
    assert entries[0]["error"] == "Division by zero"
    assert entries[0]["result"] is None
