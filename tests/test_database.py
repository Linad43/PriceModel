import sqlite3
from contextlib import closing

import pytest

from src.database import Database


def test_database_created(database: Database) -> None:
    assert database.db_path.exists()


def test_tables_created(database: Database) -> None:
    with closing(database.connect()) as connection:
        rows = connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            """
        ).fetchall()

        tables = {row["name"] for row in rows}

    assert tables == {
        "companies",
        "products",
        "sales",
        "import_history",
    }


def test_indexes_created(database: Database) -> None:
    with closing(database.connect()) as connection:
        rows = connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'index'
            """
        ).fetchall()

        indexes = {row["name"] for row in rows}

    assert "idx_sales_company" in indexes
    assert "idx_sales_product_company" in indexes


def test_foreign_keys_enabled(database: Database) -> None:
    with closing(database.connect()) as connection:
        result = connection.execute(
            "PRAGMA foreign_keys"
        ).fetchone()

    assert result[0] == 1


def test_invalid_foreign_key(database: Database) -> None:
    with closing(database.connect()) as connection:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO sales (
                    company_id,
                    product_id,
                    price,
                    count,
                    add_cost
                )
                VALUES (999, 999, 100, 10, 20)
                """
            )


def test_repeated_initialization(database: Database) -> None:
    database.initialize()
    database.initialize()

    assert database.db_path.exists()