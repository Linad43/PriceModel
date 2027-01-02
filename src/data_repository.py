from contextlib import closing

import pandas as pd
import hashlib
from src.database import Database


class DataRepository:
    """Класс для получения данных из базы данных."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def get_companies(self) -> list[str]:
        """Возвращает список компаний."""
        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                "SELECT name FROM companies ORDER BY name"
            ).fetchall()

        return [row["name"] for row in rows]

    def get_products(self) -> list[str]:
        """Возвращает список товаров."""
        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                "SELECT name FROM products ORDER BY name"
            ).fetchall()

        return [row["name"] for row in rows]

    def get_sales_count(self) -> int:
        """Возвращает общее количество записей."""
        with closing(self.database.connect()) as connection:
            result = connection.execute("SELECT COUNT(*) FROM sales").fetchone()

        return result[0]

    def get_sales_data(
            self,
            company: str | None = None,
            product: str | None = None,
    ) -> pd.DataFrame:
        """Возвращает данные с возможностью фильтрации."""
        query = """
            SELECT
                s.price,
                s.count,
                s.add_cost,
                c.name AS company,
                p.name AS product
            FROM sales AS s
            JOIN companies AS c ON s.company_id = c.id
            JOIN products AS p ON s.product_id = p.id
            WHERE 1 = 1
        """

        params = []

        if company is not None:
            query += " AND c.name = ?"
            params.append(company)

        if product is not None:
            query += " AND p.name = ?"
            params.append(product)

        with closing(self.database.connect()) as connection:
            return pd.read_sql_query(
                query,
                connection,
                params=params,
            )

    def get_competitor_prices(
            self,
            company: str,
            product: str,
    ) -> pd.DataFrame:
        """Возвращает статистику цен конкурентов."""
        query = """
            SELECT
                c.name AS company,
                AVG(s.price) AS average_price,
                MIN(s.price) AS min_price,
                MAX(s.price) AS max_price,
                COUNT(*) AS records_count
            FROM sales AS s
            JOIN companies AS c ON s.company_id = c.id
            JOIN products AS p ON s.product_id = p.id
            WHERE p.name = ?
                AND c.name != ?
            GROUP BY c.id, c.name
            ORDER BY average_price
        """

        with closing(self.database.connect()) as connection:
            return pd.read_sql_query(
                query,
                connection,
                params=(product, company),
            )

    def get_price_statistics(
            self,
            company: str,
            product: str,
    ) -> dict:
        """Возвращает статистику цен выбранного товара."""
        query = """
            SELECT
                AVG(
                    CASE WHEN c.name = ? THEN s.price END
                ) AS historical_price,

                MIN(
                    CASE WHEN c.name = ? THEN s.price END
                ) AS historical_min_price,

                MAX(
                    CASE WHEN c.name = ? THEN s.price END
                ) AS historical_max_price,

                AVG(
                    CASE WHEN c.name != ? THEN s.price END
                ) AS competitor_price,

                MIN(
                    CASE WHEN c.name != ? THEN s.price END
                ) AS competitor_min_price,

                MAX(
                    CASE WHEN c.name != ? THEN s.price END
                ) AS competitor_max_price,

                MIN(s.price) AS market_min_price,
                MAX(s.price) AS market_max_price

            FROM sales AS s
            JOIN companies AS c ON s.company_id = c.id
            JOIN products AS p ON s.product_id = p.id

            WHERE p.name = ?
        """

        params = (company,) * 6 + (product,)

        with closing(self.database.connect()) as connection:
            row = connection.execute(
                query,
                params,
            ).fetchone()

        statistics = dict(row)

        historical = statistics["historical_price"]
        competitor = statistics["competitor_price"]

        statistics["price_difference"] = None
        statistics["price_difference_percent"] = None

        if historical is not None and competitor is not None:
            difference = historical - competitor

            statistics["price_difference"] = difference

            if competitor > 0:
                statistics["price_difference_percent"] = difference / competitor * 100

        return statistics

    def get_data_revision(self) -> str:
        """Возвращает контрольную версию данных."""
        query = """
            SELECT file_hash
            FROM import_history
            ORDER BY file_hash
        """

        with closing(self.database.connect()) as connection:
            rows = connection.execute(query).fetchall()

        revision = hashlib.sha256()

        for row in rows:
            revision.update(
                row["file_hash"].encode("utf-8")
            )

        return revision.hexdigest()
    def get_import_history(self) -> pd.DataFrame:
        """Возвращает историю импорта CSV-файлов."""

        query = """
            SELECT
                file_name,
                imported_at,
                rows_count
            FROM import_history
            ORDER BY imported_at DESC, id DESC
        """

        with closing(self.database.connect()) as connection:
            return pd.read_sql_query(
                query,
                connection,
            )
