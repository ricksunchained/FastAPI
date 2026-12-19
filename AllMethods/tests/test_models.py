"""Tests for the Employee and EmployeeUpdate models."""

import pytest
from pydantic import ValidationError

from AllMethods.app.models.employee_model import Employee, EmployeeUpdate
from AllMethods.tests.conftest import make_employee


def valid_payload(**overrides) -> dict:
    payload = {
        "emp_no": 1,
        "birth_date": "1990-05-17",
        "first_name": "Ada",
        "last_name": "Lovelace",
        "gender": "F",
        "hire_date": "2020-01-06",
    }
    payload.update(overrides)
    return payload


def test_employee_accepts_valid_data_and_parses_date_text() -> None:
    employee = Employee(**valid_payload())

    assert employee.birth_date.year == 1990
    assert employee.hire_date.month == 1


@pytest.mark.parametrize(
    "field, value",
    [
        ("emp_no", 0),
        ("emp_no", -5),
        ("emp_no", "7"),  # strict: text is not an int
        ("first_name", ""),
        ("first_name", "x" * 15),
        ("last_name", ""),
        ("last_name", "x" * 17),
        ("gender", "X"),
        ("birth_date", "not-a-date"),
        ("hire_date", "2020-13-40"),
    ],
)
def test_employee_rejects_invalid_values(field: str, value: object) -> None:
    with pytest.raises(ValidationError):
        Employee(**valid_payload(**{field: value}))


def test_employee_accepts_maximum_name_lengths() -> None:
    employee = make_employee(first_name="x" * 14, last_name="y" * 16)

    assert len(employee.first_name) == 14
    assert len(employee.last_name) == 16


@pytest.mark.parametrize("missing", ["emp_no", "birth_date", "first_name", "last_name", "gender", "hire_date"])
def test_employee_requires_every_field(missing: str) -> None:
    payload = valid_payload()
    del payload[missing]

    with pytest.raises(ValidationError):
        Employee(**payload)


def test_update_allows_empty_and_partial_changes() -> None:
    assert EmployeeUpdate().model_dump(exclude_unset=True) == {}
    assert EmployeeUpdate(first_name="Grace").model_dump(exclude_unset=True) == {"first_name": "Grace"}


def test_update_rejects_unknown_fields() -> None:
    with pytest.raises(ValidationError):
        EmployeeUpdate(emp_no=5)  # type: ignore[call-arg]


def test_update_validates_supplied_fields() -> None:
    with pytest.raises(ValidationError):
        EmployeeUpdate(first_name="x" * 15)
    with pytest.raises(ValidationError):
        EmployeeUpdate(gender="Z")  # type: ignore[arg-type]
