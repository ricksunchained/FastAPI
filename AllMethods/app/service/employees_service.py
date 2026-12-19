"""Business logic for employees.

This module knows nothing about HTTP or SQL. It raises its own exceptions and
leaves the API layer to turn them into status codes.
"""

import logging

from AllMethods.app.exceptions import EmployeeNotFoundError
from AllMethods.app.models.employee_model import Employee, EmployeeUpdate
from AllMethods.app.repositories.employee_repository import EmployeeRepository

logger = logging.getLogger(__name__)


class EmployeeService:
    """Create, read, update and delete employees."""

    def __init__(self, repository: EmployeeRepository) -> None:
        self._repository = repository

    def get_page(self, offset: int, limit: int) -> tuple[list[Employee], int]:
        """Return one page of employees and the total number of employees."""
        return self._repository.find_page(offset, limit), self._repository.count()

    def get_by_id(self, emp_no: int) -> Employee:
        """Return one employee, or raise EmployeeNotFoundError."""
        employee = self._repository.find_by_id(emp_no)
        if employee is None:
            logger.warning("Employee emp_no=%s not found", emp_no)
            raise EmployeeNotFoundError(f"Employee {emp_no} not found")
        return employee

    def create(self, employee: Employee) -> Employee:
        """Add a new employee, or raise EmployeeAlreadyExistsError."""
        self._repository.insert(employee)
        # Only emp_no is logged: names and birth dates are personal data.
        logger.info("Created employee emp_no=%s", employee.emp_no)
        return employee

    def replace(self, emp_no: int, employee: Employee) -> Employee:
        """Overwrite an existing employee (PUT)."""
        if not self._repository.update(employee):
            logger.warning("Employee emp_no=%s not found", emp_no)
            raise EmployeeNotFoundError(f"Employee {emp_no} not found")

        logger.info("Replaced employee emp_no=%s", emp_no)
        return employee

    def update(self, emp_no: int, changes: EmployeeUpdate) -> Employee:
        """Change only the fields that were supplied (PATCH)."""
        current = self.get_by_id(emp_no)

        # Explicit nulls are skipped, so a field can't be blanked out.
        supplied = changes.model_dump(exclude_unset=True, exclude_none=True)
        if not supplied:
            return current

        updated = Employee(**{**current.model_dump(), **supplied})
        self._repository.update(updated)

        logger.info("Updated employee emp_no=%s fields=%s", emp_no, sorted(supplied))
        return updated

    def delete(self, emp_no: int) -> None:
        """Remove an employee."""
        if not self._repository.delete(emp_no):
            logger.warning("Employee emp_no=%s not found", emp_no)
            raise EmployeeNotFoundError(f"Employee {emp_no} not found")

        logger.info("Deleted employee emp_no=%s", emp_no)
