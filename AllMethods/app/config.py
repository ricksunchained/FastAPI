"""Application settings, read from environment variables or the .env file."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

# Finds the .env file by searching upwards from this file's folder.
load_dotenv()


@dataclass(frozen=True)
class DatabaseSettings:
    """Where and how to connect to MySQL."""

    host: str
    port: int
    user: str
    password: str
    name: str
    # Path to the CA certificate file. When set, the connection uses SSL (needed by Azure).
    ssl_ca: str | None = None

    @classmethod
    def from_env(cls) -> "DatabaseSettings":
        """Build the settings, failing early if the login is missing."""
        user = os.getenv("DB_USER")
        password = os.getenv("DB_PASSWORD")
        if not user or password is None:
            raise RuntimeError("Set DB_USER and DB_PASSWORD in your .env file or environment.")

        return cls(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "3306")),
            user=user,
            password=password,
            name=os.getenv("DB_NAME", "employees"),
            ssl_ca=os.getenv("DB_SSL_CA") or None,
        )
