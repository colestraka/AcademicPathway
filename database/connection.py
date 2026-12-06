"""Manage SQLite database connections and initialization."""

import sqlite3
from pathlib import Path
from contextlib import contextmanager
from collections.abc import Iterator


class DatabaseManager:
    """Manage connections to the academic planning database."""

    def __init__(self, database_path: str | Path) -> None:
        """Initialize the database manager.

        Args:
            database_path: Path to the SQLite database file.
        """
        self.database_path = Path(database_path)

    @contextmanager
    def get_connection(self) -> Iterator[sqlite3.Connection]:
        """Provide a managed database connection.

        Automatically commit successful transactions, roll back
        failed transactions, and close the connection.

        Yields:
            An active SQLite database connection.
        """
        connection = sqlite3.connect(self.database_path)

        try:
            connection.row_factory = sqlite3.Row

            # SQLite requires foreign key enforcement per connection.
            connection.execute("PRAGMA foreign_keys = ON")

            yield connection
            connection.commit()

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()

    def initialize_database(self) -> None:
        """Create database tables using the SQL schema file."""
        schema_path = Path(__file__).with_name("schema.sql")

        schema = schema_path.read_text(encoding="utf-8")

        with self.get_connection() as connection:
            connection.executescript(schema)