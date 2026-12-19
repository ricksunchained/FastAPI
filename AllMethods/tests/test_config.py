"""Tests for DatabaseSettings."""

import pytest

from AllMethods.app.config import DatabaseSettings

ENV_NAMES = ("DB_HOST", "DB_PORT", "DB_USER", "DB_PASSWORD", "DB_NAME", "DB_SSL_CA")


@pytest.fixture(autouse=True)
def clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ENV_NAMES:
        monkeypatch.delenv(name, raising=False)


def test_reads_every_value_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DB_HOST", "db.example")
    monkeypatch.setenv("DB_PORT", "3307")
    monkeypatch.setenv("DB_USER", "app")
    monkeypatch.setenv("DB_PASSWORD", "secret")
    monkeypatch.setenv("DB_NAME", "staff")

    settings = DatabaseSettings.from_env()

    assert settings == DatabaseSettings("db.example", 3307, "app", "secret", "staff")


def test_uses_defaults_for_host_port_and_name(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DB_USER", "app")
    monkeypatch.setenv("DB_PASSWORD", "secret")

    settings = DatabaseSettings.from_env()

    assert (settings.host, settings.port, settings.name) == ("localhost", 3306, "employees")


def test_empty_password_is_allowed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DB_USER", "root")
    monkeypatch.setenv("DB_PASSWORD", "")

    assert DatabaseSettings.from_env().password == ""


def test_missing_user_fails_early(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DB_PASSWORD", "secret")

    with pytest.raises(RuntimeError, match="DB_USER"):
        DatabaseSettings.from_env()


def test_missing_password_fails_early(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DB_USER", "app")

    with pytest.raises(RuntimeError, match="DB_PASSWORD"):
        DatabaseSettings.from_env()


def test_settings_are_immutable() -> None:
    settings = DatabaseSettings("h", 1, "u", "p", "n")

    with pytest.raises(AttributeError):
        settings.host = "other"  # type: ignore[misc]


def test_ssl_is_off_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DB_USER", "app")
    monkeypatch.setenv("DB_PASSWORD", "secret")

    assert DatabaseSettings.from_env().ssl_ca is None


def test_ssl_ca_is_read_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DB_USER", "app")
    monkeypatch.setenv("DB_PASSWORD", "secret")
    monkeypatch.setenv("DB_SSL_CA", "/certs/ca.pem")

    assert DatabaseSettings.from_env().ssl_ca == "/certs/ca.pem"


def test_empty_ssl_ca_counts_as_not_set(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DB_USER", "app")
    monkeypatch.setenv("DB_PASSWORD", "secret")
    monkeypatch.setenv("DB_SSL_CA", "")

    assert DatabaseSettings.from_env().ssl_ca is None
