"""Tests for EmployeeService, using an in-memory repository."""

from datetime import date

import pytest

from AllMethods.app.exceptions import EmployeeAlreadyExistsError, EmployeeNotFoundError
from AllMethods.app.models.employee_model import EmployeeUpdate
from AllMethods.tests.conftest import make_employee


def test_get_page_returns_slice_and_total(service) -> None:
    for number in range(1, 6):
        service.create(make_employee(number))

    employees, total = service.get_page(offset=1, limit=2)

    assert [e.emp_no for e in employees] == [2, 3]
    assert total == 5


def test_get_page_on_empty_store(service) -> None:
    assert service.get_page(0, 10) == ([], 0)


def test_create_stores_and_returns_employee(service, repository) -> None:
    created = service.create(make_employee(1))

    assert created.emp_no == 1
    assert repository.rows[1] == created


def test_create_duplicate_raises(service) -> None:
    service.create(make_employee(1))

    with pytest.raises(EmployeeAlreadyExistsError):
        service.create(make_employee(1))


def test_get_by_id_returns_employee(service) -> None:
    service.create(make_employee(1))

    assert service.get_by_id(1).first_name == "Ada"


def test_get_by_id_missing_raises(service) -> None:
    with pytest.raises(EmployeeNotFoundError, match="99"):
        service.get_by_id(99)


def test_replace_overwrites_every_field(service) -> None:
    service.create(make_employee(1))
    replacement = make_employee(1, first_name="Grace", gender="F", hire_date=date(2021, 2, 3))

    assert service.replace(1, replacement) == replacement
    assert service.get_by_id(1).first_name == "Grace"


def test_replace_missing_raises(service) -> None:
    with pytest.raises(EmployeeNotFoundError):
        service.replace(1, make_employee(1))


def test_update_changes_only_supplied_fields(service) -> None:
    service.create(make_employee(1))

    updated = service.update(1, EmployeeUpdate(last_name="Hopper"))

    assert updated.last_name == "Hopper"
    assert updated.first_name == "Ada"
    assert service.get_by_id(1).last_name == "Hopper"


def test_update_with_no_changes_returns_current_without_writing(service, repository) -> None:
    service.create(make_employee(1))
    calls: list[object] = []
    repository.update = lambda employee: calls.append(employee) or True  # type: ignore[method-assign]

    result = service.update(1, EmployeeUpdate())

    assert result.first_name == "Ada"
    assert calls == []


def test_update_ignores_explicit_nulls(service) -> None:
    service.create(make_employee(1))

    updated = service.update(1, EmployeeUpdate(first_name=None, last_name="Hopper"))

    assert updated.first_name == "Ada"
    assert updated.last_name == "Hopper"


def test_update_missing_raises(service) -> None:
    with pytest.raises(EmployeeNotFoundError):
        service.update(1, EmployeeUpdate(first_name="Grace"))


def test_delete_removes_employee(service, repository) -> None:
    service.create(make_employee(1))

    service.delete(1)

    assert 1 not in repository.rows


def test_delete_missing_raises(service) -> None:
    with pytest.raises(EmployeeNotFoundError):
        service.delete(1)
