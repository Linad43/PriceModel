import sqlite3
from pathlib import Path

from src.config import DATABASE_PATH, SCHEMA_PATH


class Database:
    """Класс для работы с базой данных SQLite."""

    def __init__(
        self,
        db_path: Path = DATABASE_PATH
    ) -> None:
        self.db_path = db_path

    def connect(self) -> sqlite3.Connection:
        """Создаёт подключение к базе данных."""
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")

        return connection

    def initialize(self) -> None:
        """Создаёт таблицы и индексы базы данных."""
        self.db_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        schema = SCHEMA_PATH.read_text(encoding="utf-8")
        connection = self.connect()

        try:
            connection.executescript(schema)
            connection.commit()
        except sqlite3.Error:
            connection.rollback()
            raise
        finally:
            connection.close()