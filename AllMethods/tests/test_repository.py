"""Tests for EmployeeRepository, using a fake Database and cursor."""

from contextlib import contextmanager
from datetime import date
from unittest.mock import MagicMock

import pymysql
import pytest

from AllMethods.app.exceptions import EmployeeAlreadyExistsError
from AllMethods.app.repositories.employee_repository import EmployeeRepository
from AllMethods.tests.conftest import make_employee

ROW = {
    "emp_no": 1,
    "birth_date": date(1990, 5, 17),
    "first_name": "Ada",
    "last_name": "Lovelace",
    "gender": "F",
    "hire_date": date(2020, 1, 6),
}


@pytest.fixture
def cursor() -> MagicMock:
    return MagicMock(name="cursor")


@pytest.fixture
def repo(cursor: MagicMock) -> EmployeeRepository:
    database = MagicMock(name="database")

    @contextmanager
    def fake_cursor():
        yield cursor

    database.cursor = fake_cursor
    return EmployeeRepository(database)


def test_find_page_passes_offset_and_limit_as_parameters(repo, cursor) -> None:
    cursor.fetchall.return_value = [ROW]

    result = repo.find_page(offset=20, limit=10)

    sql, params = cursor.execute.call_args.args
    assert "LIMIT %(limit)s OFFSET %(offset)s" in sql
    assert params == {"offset": 20, "limit": 10}
    assert result == [make_employee(1)]


def test_find_page_returns_empty_list_when_no_rows(repo, cursor) -> None:
    cursor.fetchall.return_value = []

    assert repo.find_page(0, 10) == []


def test_count_returns_total(repo, cursor) -> None:
    cursor.fetchone.return_value = {"total": 42}

    assert repo.count() == 42


def test_count_treats_missing_row_as_zero(repo, cursor) -> None:
    cursor.fetchone.return_value = None

    assert repo.count() == 0


def test_find_by_id_returns_employee(repo, cursor) -> None:
    cursor.fetchone.return_value = ROW

    assert repo.find_by_id(1) == make_employee(1)
    assert cursor.execute.call_args.args[1] == {"emp_no": 1}


def test_find_by_id_returns_none_when_missing(repo, cursor) -> None:
    cursor.fetchone.return_value = None

    assert repo.find_by_id(99) is None


def test_insert_sends_every_column(repo, cursor) -> None:
    employee = make_employee(5)

    repo.insert(employee)

    sql, params = cursor.execute.call_args.args
    assert sql.startswith("INSERT INTO employees")
    assert params == employee.model_dump()


def test_insert_duplicate_raises_already_exists(repo, cursor) -> None:
    cursor.execute.side_effect = pymysql.err.IntegrityError(1062, "duplicate")

    with pytest.raises(EmployeeAlreadyExistsError, match="5"):
        repo.insert(make_employee(5))


@pytest.mark.parametrize("rowcount, expected", [(1, True), (0, False)])
def test_update_reports_whether_a_row_matched(repo, cursor, rowcount: int, expected: bool) -> None:
    cursor.execute.return_value = rowcount

    assert repo.update(make_employee(1)) is expected
    assert cursor.execute.call_args.args[0].startswith("UPDATE employees")


@pytest.mark.parametrize("rowcount, expected", [(1, True), (0, False)])
def test_delete_reports_whether_a_row_matched(repo, cursor, rowcount: int, expected: bool) -> None:
    cursor.execute.return_value = rowcount

    assert repo.delete(1) is expected
    assert cursor.execute.call_args.args[1] == {"emp_no": 1}


def test_queries_never_embed_values_in_sql(repo, cursor) -> None:
    """A hostile id must travel as a parameter, not inside the SQL text."""
    cursor.fetchone.return_value = None

    repo.find_by_id("1; DROP TABLE employees")  # type: ignore[arg-type]

    sql, params = cursor.execute.call_args.args
    assert "DROP" not in sql
    assert params == {"emp_no": "1; DROP TABLE employees"}
