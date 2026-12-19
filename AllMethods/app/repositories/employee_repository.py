"""Data access for employees, stored in a MySQL table.

Only this module knows about SQL (connections live in the database package), so the service and router stay unchanged
if the storage ever moves somewhere else.
"""

import logging

import pymysql

from AllMethods.app.database.connection import Database
from AllMethods.app.exceptions import EmployeeAlreadyExistsError
from AllMethods.app.models.employee_model import Employee

logger = logging.getLogger(__name__)

# Every query uses %(name)s placeholders, never string formatting of values,
# so user input cannot change the meaning of a query (SQL injection).
_COLUMNS = "emp_no, birth_date, first_name, last_name, gender, hire_date"

_SELECT_PAGE = f"SELECT {_COLUMNS} FROM employees ORDER BY emp_no LIMIT %(limit)s OFFSET %(offset)s"
_SELECT_ONE = f"SELECT {_COLUMNS} FROM employees WHERE emp_no = %(emp_no)s"
_COUNT = "SELECT COUNT(*) AS total FROM employees"
_INSERT = (
    f"INSERT INTO employees ({_COLUMNS}) "
    "VALUES (%(emp_no)s, %(birth_date)s, %(first_name)s, %(last_name)s, %(gender)s, %(hire_date)s)"
)
_UPDATE = (
    "UPDATE employees SET birth_date = %(birth_date)s, first_name = %(first_name)s, "
    "last_name = %(last_name)s, gender = %(gender)s, hire_date = %(hire_date)s "
    "WHERE emp_no = %(emp_no)s"
)
_DELETE = "DELETE FROM employees WHERE emp_no = %(emp_no)s"


class EmployeeRepository:
    """Create, read, update and delete rows in the employees table."""

    def __init__(self, database: Database) -> None:
        self._db = database

    def find_page(self, offset: int, limit: int) -> list[Employee]:
        """Return one page of employees, ordered by emp_no."""
        with self._db.cursor() as cursor:
            cursor.execute(_SELECT_PAGE, {"offset": offset, "limit": limit})
            return [Employee(**row) for row in cursor.fetchall()]

    def count(self) -> int:
        """Return how many employees exist."""
        with self._db.cursor() as cursor:
            cursor.execute(_COUNT)
            row = cursor.fetchone()
        # COUNT(*) always returns one row; treat a missing row as zero.
        return row["total"] if row else 0

    def find_by_id(self, emp_no: int) -> Employee | None:
        """Return one employee, or None if there is no such emp_no."""
        with self._db.cursor() as cursor:
            cursor.execute(_SELECT_ONE, {"emp_no": emp_no})
            row = cursor.fetchone()
        return Employee(**row) if row else None

    def insert(self, employee: Employee) -> None:
        """Add an employee, or raise EmployeeAlreadyExistsError."""
        try:
            with self._db.cursor() as cursor:
                cursor.execute(_INSERT, employee.model_dump())
        except pymysql.err.IntegrityError as error:
            # The only constraint on this table is the emp_no primary key.
            logger.warning("Insert rejected: emp_no=%s already exists", employee.emp_no)
            raise EmployeeAlreadyExistsError(f"Employee {employee.emp_no} already exists") from error

    def update(self, employee: Employee) -> bool:
        """Overwrite an employee's columns. Returns False if emp_no doesn't exist."""
        with self._db.cursor() as cursor:
            return cursor.execute(_UPDATE, employee.model_dump()) > 0

    def delete(self, emp_no: int) -> bool:
        """Remove an employee. Returns False if emp_no doesn't exist."""
        with self._db.cursor() as cursor:
            return cursor.execute(_DELETE, {"emp_no": emp_no}) > 0
