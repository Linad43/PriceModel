import csv
import hashlib
import sqlite3
from pathlib import Path

from src.config import CSV_PATH
from src.database.database import Database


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
        rows = connection.execute("SELECT id, name FROM companies")

        return {row["name"]: row["id"] for row in rows}

    @staticmethod
    def _load_products(
        connection: sqlite3.Connection,
    ) -> dict[str, int]:
        """Загружает существующие товары."""
        rows = connection.execute("SELECT id, name FROM products")

        return {row["name"]: row["id"] for row in rows}

    @staticmethod
    def _get_or_create_company(
        connection: sqlite3.Connection,
        companies: dict[str, int],
        company: str,
    ) -> int:
        """Возвращает ID существующей или новой компании."""

        if company not in companies:
            cursor = connection.execute(
                "INSERT INTO companies (name) VALUES (?)",
                (company,),
            )

            company_id = cursor.lastrowid

            if company_id is None:
                raise RuntimeError("Не удалось получить ID компании.")

            companies[company] = company_id

        return companies[company]

    @staticmethod
    def _get_or_create_product(
        connection: sqlite3.Connection,
        products: dict[str, int],
        product: str,
    ) -> int:
        """Возвращает ID существующего или нового товара."""

        if product not in products:
            cursor = connection.execute(
                "INSERT INTO products (name) VALUES (?)",
                (product,),
            )

            product_id = cursor.lastrowid

            if product_id is None:
                raise RuntimeError("Не удалось получить ID товара.")

            products[product] = product_id

        return products[product]

    @staticmethod
    def _validate_row(
        row: dict[str, str],
    ) -> tuple[str, str, int, int, int]:
        """Проверяет и преобразует данные строки CSV."""

        company = row["company"].strip()
        product = row["product"].strip()

        price = int(row["price"])
        count = int(row["count"])
        add_cost = int(row["add_cost"])

        if not company or not product:
            raise ValueError("Название компании или товара пустое.")

        if min(price, count, add_cost) < 0:
            raise ValueError("Обнаружено отрицательное значение.")

        return company, product, price, count, add_cost

    def _import_rows(
        self,
        connection: sqlite3.Connection,
    ) -> int:
        """Читает CSV и записывает данные пакетами."""

        companies = self._load_companies(connection)
        products = self._load_products(connection)

        batch: list[tuple[int, int, int, int, int]] = []
        imported_count = 0

        with self.csv_path.open(
            mode="r",
            encoding="utf-8-sig",
            newline="",
        ) as file:
            reader = csv.DictReader(file)

            if not self.REQUIRED_COLUMNS.issubset(reader.fieldnames or []):
                raise ValueError("Некорректная структура CSV.")

            for row in reader:
                company, product, price, count, add_cost = self._validate_row(row)

                company_id = self._get_or_create_company(
                    connection,
                    companies,
                    company,
                )

                product_id = self._get_or_create_product(
                    connection,
                    products,
                    product,
                )

                batch.append(
                    (
                        company_id,
                        product_id,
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

        return imported_count

    def _save_import_history(
        self,
        connection: sqlite3.Connection,
        file_hash: str,
        imported_count: int,
    ) -> None:
        """Сохраняет информацию об импортированном файле."""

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

    def import_data(self) -> int:
        """Импортирует CSV и возвращает количество записей."""

        connection = self.database.connect()

        try:
            connection.execute("BEGIN IMMEDIATE")

            file_hash = self._calculate_file_hash()

            if self._is_file_imported(connection, file_hash):
                connection.rollback()
                return 0

            imported_count = self._import_rows(connection)

            self._save_import_history(
                connection,
                file_hash,
                imported_count,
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
