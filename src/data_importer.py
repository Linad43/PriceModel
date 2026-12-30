import csv
import hashlib
import sqlite3
from pathlib import Path

from src.config import CSV_PATH
from src.database import Database


class DataImporter:
    """Импорт данных из CSV в базу данных."""

    REQUIRED_COLUMNS = {
        "price",
        "count",
        "add_cost",
        "company",
        "product",
    }

    def __init__(
            self,
            database: Database,
            csv_path: Path = CSV_PATH,
            batch_size: int = 10000,
    ) -> None:
        if batch_size <= 0:
            raise ValueError("Размер пакета должен быть больше нуля.")

        self.database = database
        self.csv_path = csv_path
        self.batch_size = batch_size

    @staticmethod
    def _load_companies(
            connection: sqlite3.Connection,
    ) -> dict[str, int]:
        """Загружает существующие компании."""
        rows = connection.execute(
            "SELECT id, name FROM companies"
        )

        return {row["name"]: row["id"] for row in rows}

    @staticmethod
    def _load_products(
            connection: sqlite3.Connection,
    ) -> dict[str, int]:
        """Загружает существующие товары."""
        rows = connection.execute(
            "SELECT id, name FROM products"
        )

        return {row["name"]: row["id"] for row in rows}

    def import_data(self) -> int:
        """Импортирует CSV и возвращает количество записей."""
        connection = self.database.connect()

        try:
            connection.execute("BEGIN IMMEDIATE")

            file_hash = self._calculate_file_hash()

            if self._is_file_imported(connection, file_hash):
                connection.rollback()
                return 0

            companies = self._load_companies(connection)
            products = self._load_products(connection)

            batch = []
            imported_count = 0

            with self.csv_path.open(
                    mode="r",
                    encoding="utf-8-sig",
                    newline="",
            ) as file:
                reader = csv.DictReader(file)

                if not self.REQUIRED_COLUMNS.issubset(
                        reader.fieldnames or []
                ):
                    raise ValueError("Некорректная структура CSV.")

                for row in reader:
                    company = row["company"].strip()
                    product = row["product"].strip()

                    price = int(row["price"])
                    count = int(row["count"])
                    add_cost = int(row["add_cost"])

                    if not company or not product:
                        raise ValueError(
                            "Название компании или товара пустое."
                        )

                    if min(price, count, add_cost) < 0:
                        raise ValueError(
                            "Обнаружено отрицательное значение."
                        )

                    if company not in companies:
                        cursor = connection.execute(
                            "INSERT INTO companies (name) VALUES (?)",
                            (company,),
                        )
                        companies[company] = cursor.lastrowid

                    if product not in products:
                        cursor = connection.execute(
                            "INSERT INTO products (name) VALUES (?)",
                            (product,),
                        )
                        products[product] = cursor.lastrowid

                    batch.append(
                        (
                            companies[company],
                            products[product],
                            price,
                            count,
                            add_cost,
                        )
                    )

                    if len(batch) >= self.batch_size:
                        self._insert_batch(connection, batch)
                        imported_count += len(batch)
                        batch.clear()

                if batch:
                    self._insert_batch(connection, batch)
                    imported_count += len(batch)

            connection.execute(
                """
                INSERT INTO import_history (
                    file_name,
                    file_hash,
                    rows_count
                )
                VALUES (?, ?, ?)
                """,
                (
                    self.csv_path.name,
                    file_hash,
                    imported_count,
                ),
            )

            connection.commit()

            return imported_count

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()

    @staticmethod
    def _insert_batch(
            connection: sqlite3.Connection,
            batch: list[tuple[int, int, int, int, int]],
    ) -> None:
        """Добавляет пакет записей в таблицу sales."""
        connection.executemany(
            """
            INSERT INTO sales (
                company_id,
                product_id,
                price,
                count,
                add_cost
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            batch,
        )

    def _calculate_file_hash(self) -> str:
        """Вычисляет контрольную сумму CSV-файла."""
        with self.csv_path.open("rb") as file:
            return hashlib.file_digest(
                file,
                "sha256",
            ).hexdigest()

    @staticmethod
    def _is_file_imported(
            connection: sqlite3.Connection,
            file_hash: str,
    ) -> bool:
        """Проверяет наличие файла в истории импорта."""
        result = connection.execute(
            """
            SELECT 1
            FROM import_history
            WHERE file_hash = ?
            """,
            (file_hash,),
        ).fetchone()

        return result is not None