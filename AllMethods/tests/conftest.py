"""Shared test fixtures. No test here needs a real MySQL server."""

from datetime import date

import pytest
from fastapi.testclient import TestClient

from AllMethods.app.exceptions import EmployeeAlreadyExistsError
from AllMethods.app.models.employee_model import Employee
from AllMethods.app.router.employee_router import get_employee_service
from AllMethods.app.service.employees_service import EmployeeService
from AllMethods.main import app


def make_employee(emp_no: int = 1, **overrides) -> Employee:
    """Build a valid employee; override any field by keyword."""
    values = {
        "emp_no": emp_no,
        "birth_date": date(1990, 5, 17),
        "first_name": "Ada",
        "last_name": "Lovelace",
        "gender": "F",
        "hire_date": date(2020, 1, 6),
    }
    values.update(overrides)
    return Employee(**values)


class InMemoryEmployeeRepository:
    """Stands in for EmployeeRepository, with the same method names."""

    def __init__(self) -> None:
        self.rows: dict[int, Employee] = {}

    def find_page(self, offset: int, limit: int) -> list[Employee]:
        ordered = [self.rows[key] for key in sorted(self.rows)]
        return ordered[offset : offset + limit]

    def count(self) -> int:
        return len(self.rows)

    def find_by_id(self, emp_no: int) -> Employee | None:
        return self.rows.get(emp_no)

    def insert(self, employee: Employee) -> None:
        if employee.emp_no in self.rows:
            raise EmployeeAlreadyExistsError(f"Employee {employee.emp_no} already exists")
        self.rows[employee.emp_no] = employee

    def update(self, employee: Employee) -> bool:
        if employee.emp_no not in self.rows:
            return False
        self.rows[employee.emp_no] = employee
        return True

    def delete(self, emp_no: int) -> bool:
        return self.rows.pop(emp_no, None) is not None


@pytest.fixture
def repository() -> InMemoryEmployeeRepository:
    return InMemoryEmployeeRepository()


@pytest.fixture
def service(repository: InMemoryEmployeeRepository) -> EmployeeService:
    return EmployeeService(repository)  # type: ignore[arg-type]


@pytest.fixture
def client(service: EmployeeService):
    """A test client whose routes use the in-memory service."""
    app.dependency_overrides[get_employee_service] = lambda: service
    yield TestClient(app)
    app.dependency_overrides.clear()
