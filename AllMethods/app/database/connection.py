"""MySQL connection and transaction handling.

Repositories ask this module for a cursor and never deal with connecting,
committing or rolling back themselves.
"""

import logging
from collections.abc import Generator
from contextlib import contextmanager

import pymysql
from pymysql.connections import Connection
from pymysql.constants import CLIENT
from pymysql.cursors import DictCursor

from AllMethods.app.config import DatabaseSettings
from AllMethods.app.exceptions import DatabaseError

logger = logging.getLogger(__name__)


class Database:
    """Hands out cursors, one connection per unit of work."""

    def __init__(self, settings: DatabaseSettings) -> None:
        self._settings = settings

    @contextmanager
    def cursor(self) -> Generator[DictCursor]:
        """Open a connection for one unit of work.

        Commits on success and rolls back on failure. A new connection per call
        is simple and safe; a connection pool would be the next step for load.
        """
        connection = self._connect()
        try:
            with connection.cursor() as cursor:
                yield cursor
            connection.commit()
        except pymysql.err.IntegrityError:
            # Callers decide what a constraint failure means.
            connection.rollback()
            raise
        except pymysql.MySQLError as error:
            connection.rollback()
            logger.exception("Database query failed")
            raise DatabaseError("The database query failed") from error
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _connect(self) -> Connection[DictCursor]:
        try:
            return pymysql.connect(
                host=self._settings.host,
                port=self._settings.port,
                user=self._settings.user,
                password=self._settings.password,
                database=self._settings.name,
                cursorclass=DictCursor,
                # Make rowcount report rows matched, not only rows changed, so
                # saving identical values is not mistaken for "not found".
                client_flag=CLIENT.FOUND_ROWS,
                connect_timeout=5,
                # None means a plain connection; a path turns on SSL.
                ssl_ca=self._settings.ssl_ca,
            )
        except pymysql.MySQLError as error:
            logger.exception(
                "Could not connect to MySQL at %s:%s",
                self._settings.host,
                self._settings.port,
            )
            raise DatabaseError("Could not connect to the database") from error
