"""End-to-end tests of the HTTP API, with an in-memory service behind it."""

import pytest
from fastapi.testclient import TestClient

from AllMethods.app.exceptions import DatabaseError
from AllMethods.app.router.employee_router import get_employee_service
from AllMethods.main import app

PAYLOAD = {
    "emp_no": 1,
    "birth_date": "1990-05-17",
    "first_name": "Ada",
    "last_name": "Lovelace",
    "gender": "F",
    "hire_date": "2020-01-06",
}


def create(client: TestClient, **overrides):
    return client.post("/employees", json={**PAYLOAD, **overrides})


# --- create -----------------------------------------------------------------

def test_post_creates_employee_with_location_header(client) -> None:
    response = create(client)

    assert response.status_code == 201
    assert response.json() == PAYLOAD
    assert response.headers["Location"] == "/employees/1"


def test_post_duplicate_returns_409(client) -> None:
    create(client)

    response = create(client)

    assert response.status_code == 409
    assert "already exists" in response.json()["detail"]


@pytest.mark.parametrize("overrides", [{"emp_no": 0}, {"gender": "X"}, {"first_name": ""}, {"hire_date": "bad"}])
def test_post_invalid_body_returns_422(client, overrides) -> None:
    assert create(client, **overrides).status_code == 422


# --- read -------------------------------------------------------------------

def test_get_one_returns_employee(client) -> None:
    create(client)

    response = client.get("/employees/1")

    assert response.status_code == 200
    assert response.json() == PAYLOAD


def test_get_missing_returns_404(client) -> None:
    response = client.get("/employees/99")

    assert response.status_code == 404
    assert "99" in response.json()["detail"]


def test_get_non_numeric_id_returns_422(client) -> None:
    assert client.get("/employees/abc").status_code == 422


def test_list_returns_page_and_total_header(client) -> None:
    for number in (1, 2, 3):
        create(client, emp_no=number)

    response = client.get("/employees", params={"offset": 1, "limit": 1})

    assert response.status_code == 200
    assert [e["emp_no"] for e in response.json()] == [2]
    assert response.headers["X-Total-Count"] == "3"


@pytest.mark.parametrize("params", [{"offset": -1}, {"limit": 0}, {"limit": 101}])
def test_list_rejects_bad_paging(client, params) -> None:
    assert client.get("/employees", params=params).status_code == 422


def test_head_returns_headers_without_body(client) -> None:
    create(client)

    response = client.head("/employees/1")

    assert response.status_code == 200
    assert response.content == b""


# --- replace (PUT) ----------------------------------------------------------

def test_put_replaces_employee(client) -> None:
    create(client)

    response = client.put("/employees/1", json={**PAYLOAD, "first_name": "Grace"})

    assert response.status_code == 200
    assert client.get("/employees/1").json()["first_name"] == "Grace"


def test_put_with_mismatched_emp_no_returns_400(client) -> None:
    create(client)

    response = client.put("/employees/1", json={**PAYLOAD, "emp_no": 2})

    assert response.status_code == 400


def test_put_missing_returns_404(client) -> None:
    assert client.put("/employees/1", json=PAYLOAD).status_code == 404


# --- update (PATCH) ---------------------------------------------------------

def test_patch_changes_only_given_fields(client) -> None:
    create(client)

    response = client.patch("/employees/1", json={"last_name": "Hopper"})

    assert response.status_code == 200
    body = response.json()
    assert body["last_name"] == "Hopper"
    assert body["first_name"] == "Ada"


def test_patch_unknown_field_returns_422(client) -> None:
    create(client)

    assert client.patch("/employees/1", json={"emp_no": 5}).status_code == 422


def test_patch_missing_returns_404(client) -> None:
    assert client.patch("/employees/1", json={"first_name": "Grace"}).status_code == 404


# --- delete -----------------------------------------------------------------

def test_delete_removes_employee(client) -> None:
    create(client)

    assert client.delete("/employees/1").status_code == 204
    assert client.get("/employees/1").status_code == 404


def test_delete_missing_returns_404(client) -> None:
    assert client.delete("/employees/1").status_code == 404


# --- options ----------------------------------------------------------------

def test_options_on_collection_lists_methods(client) -> None:
    response = client.options("/employees")

    assert response.status_code == 204
    assert response.headers["Allow"] == "GET, HEAD, POST, OPTIONS"


def test_options_on_item_lists_methods(client) -> None:
    response = client.options("/employees/1")

    assert response.status_code == 204
    assert response.headers["Allow"] == "GET, HEAD, PUT, PATCH, DELETE, OPTIONS"


# --- database failure -------------------------------------------------------

def test_database_error_returns_503_without_leaking_details() -> None:
    class BrokenService:
        def get_by_id(self, emp_no: int):
            raise DatabaseError("password rejected for user app at 10.0.0.5")

    app.dependency_overrides[get_employee_service] = lambda: BrokenService()
    try:
        response = TestClient(app).get("/employees/1")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
    assert "10.0.0.5" not in response.text
    assert "unavailable" in response.json()["detail"]
