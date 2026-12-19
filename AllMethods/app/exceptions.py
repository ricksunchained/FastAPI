"""Errors shared by the service, repository and API layers."""


class EmployeeNotFoundError(Exception):
    """No employee exists with the requested emp_no."""


class EmployeeAlreadyExistsError(Exception):
    """An employee with the same emp_no already exists."""


class DatabaseError(Exception):
    """The database could not be reached or rejected a query."""
