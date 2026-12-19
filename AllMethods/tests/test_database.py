"""Tests for Database: connecting, committing and rolling back."""

from unittest.mock import MagicMock

import pymysql
import pytest

from AllMethods.app.config import DatabaseSettings
from AllMethods.app.database import connection as connection_module
from AllMethods.app.database.connection import Database
from AllMethods.app.exceptions import DatabaseError

SETTINGS = DatabaseSettings("db.example", 3307, "app", "secret", "staff")


@pytest.fixture
def fake_connect(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    """Replace pymysql.connect; the returned mock is the connection."""
    connection = MagicMock(name="connection")
    connect = MagicMock(return_value=connection)
    monkeypatch.setattr(connection_module.pymysql, "connect", connect)
    connection.connect_mock = connect
    return connection


def test_connects_with_the_given_settings(fake_connect: MagicMock) -> None:
    with Database(SETTINGS).cursor():
        pass

    kwargs = fake_connect.connect_mock.call_args.kwargs
    assert kwargs["host"] == "db.example"
    assert kwargs["port"] == 3307
    assert kwargs["user"] == "app"
    assert kwargs["password"] == "secret"
    assert kwargs["database"] == "staff"
    assert kwargs["connect_timeout"] == 5


def test_yields_a_cursor_from_the_connection(fake_connect: MagicMock) -> None:
    with Database(SETTINGS).cursor() as cursor:
        assert cursor is fake_connect.cursor.return_value.__enter__.return_value


def test_commits_and_closes_on_success(fake_connect: MagicMock) -> None:
    with Database(SETTINGS).cursor():
        pass

    fake_connect.commit.assert_called_once()
    fake_connect.rollback.assert_not_called()
    fake_connect.close.assert_called_once()


def test_integrity_error_rolls_back_and_is_re_raised_unchanged(fake_connect: MagicMock) -> None:
    with pytest.raises(pymysql.err.IntegrityError):
        with Database(SETTINGS).cursor():
            raise pymysql.err.IntegrityError(1062, "duplicate")

    fake_connect.rollback.assert_called_once()
    fake_connect.commit.assert_not_called()
    fake_connect.close.assert_called_once()


def test_other_mysql_error_becomes_database_error(fake_connect: MagicMock) -> None:
    with pytest.raises(DatabaseError):
        with Database(SETTINGS).cursor():
            raise pymysql.err.OperationalError(2013, "lost connection")

    fake_connect.rollback.assert_called_once()
    fake_connect.close.assert_called_once()


def test_unexpected_error_rolls_back_and_propagates(fake_connect: MagicMock) -> None:
    with pytest.raises(ValueError):
        with Database(SETTINGS).cursor():
            raise ValueError("bug")

    fake_connect.rollback.assert_called_once()
    fake_connect.close.assert_called_once()


def test_connection_failure_becomes_database_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(**_kwargs):
        raise pymysql.err.OperationalError(2003, "can't connect")

    monkeypatch.setattr(connection_module.pymysql, "connect", refuse)

    with pytest.raises(DatabaseError, match="connect"):
        with Database(SETTINGS).cursor():
            pass


def test_ssl_ca_is_passed_to_the_driver(fake_connect: MagicMock) -> None:
    settings = DatabaseSettings("db.example", 3306, "app", "secret", "staff", ssl_ca="/certs/ca.pem")

    with Database(settings).cursor():
        pass

    assert fake_connect.connect_mock.call_args.kwargs["ssl_ca"] == "/certs/ca.pem"


def test_no_ssl_ca_means_plain_connection(fake_connect: MagicMock) -> None:
    with Database(SETTINGS).cursor():
        pass

    assert fake_connect.connect_mock.call_args.kwargs["ssl_ca"] is None
