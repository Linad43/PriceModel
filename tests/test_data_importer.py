from contextlib import closing
from pathlib import Path

import pytest

from src.database import Database
from src.data_importer import DataImporter


def test_import_data(
    database: Database,
    csv_file: Path,
) -> None:
    importer = DataImporter(
        database,
        csv_file,
        batch_size=2,
    )

    assert importer.import_data() == 3

    with closing(database.connect()) as connection:
        sales = connection.execute(
            "SELECT COUNT(*) FROM sales"
        ).fetchone()[0]

        companies = connection.execute(
            "SELECT COUNT(*) FROM companies"
        ).fetchone()[0]

        products = connection.execute(
            "SELECT COUNT(*) FROM products"
        ).fetchone()[0]

    assert sales == 3
    assert companies == 2
    assert products == 2


def test_repeated_import(
    database: Database,
    csv_file: Path,
) -> None:
    importer = DataImporter(database, csv_file)

    assert importer.import_data() == 3
    assert importer.import_data() == 0

    with closing(database.connect()) as connection:
        count = connection.execute(
            "SELECT COUNT(*) FROM sales"
        ).fetchone()[0]

    assert count == 3


def test_import_history(
    database: Database,
    csv_file: Path,
) -> None:
    importer = DataImporter(database, csv_file)
    importer.import_data()

    with closing(database.connect()) as connection:
        row = connection.execute(
            "SELECT * FROM import_history"
        ).fetchone()

    assert row["file_name"] == csv_file.name
    assert row["rows_count"] == 3
    assert len(row["file_hash"]) == 64


def test_renamed_file(
    database: Database,
    csv_file: Path,
) -> None:
    importer = DataImporter(database, csv_file)
    assert importer.import_data() == 3

    renamed_file = csv_file.with_name("renamed.csv")
    csv_file.rename(renamed_file)

    importer = DataImporter(database, renamed_file)

    assert importer.import_data() == 0


def test_invalid_batch_size(
    database: Database,
    csv_file: Path,
) -> None:
    with pytest.raises(ValueError):
        DataImporter(database, csv_file, batch_size=0)


def test_invalid_columns(
    database: Database,
    csv_file: Path,
) -> None:
    csv_file.write_text(
        "price,company\n100,Amazon\n",
        encoding="utf-8",
    )

    importer = DataImporter(database, csv_file)

    with pytest.raises(ValueError):
        importer.import_data()


def test_negative_values(
    database: Database,
    csv_file: Path,
) -> None:
    csv_file.write_text(
        "price,count,add_cost,company,product\n"
        "-100,10,20,Amazon,ThinkPad\n",
        encoding="utf-8",
    )

    importer = DataImporter(database, csv_file)

    with pytest.raises(ValueError):
        importer.import_data()


def test_empty_company(
    database: Database,
    csv_file: Path,
) -> None:
    csv_file.write_text(
        "price,count,add_cost,company,product\n"
        "100,10,20,,ThinkPad\n",
        encoding="utf-8",
    )

    importer = DataImporter(database, csv_file)

    with pytest.raises(ValueError):
        importer.import_data()


def test_import_rollback(
    database: Database,
    csv_file: Path,
) -> None:
    csv_file.write_text(
        "price,count,add_cost,company,product\n"
        "100,10,20,Amazon,ThinkPad\n"
        "-200,20,30,Apple,MacBook\n",
        encoding="utf-8",
    )

    importer = DataImporter(
        database,
        csv_file,
        batch_size=1,
    )

    with pytest.raises(ValueError):
        importer.import_data()

    with closing(database.connect()) as connection:
        for table in (
            "sales",
            "companies",
            "products",
            "import_history",
        ):
            count = connection.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            assert count == 0


def test_import_new_file(
    database: Database,
    csv_file: Path,
) -> None:
    importer = DataImporter(database, csv_file)
    assert importer.import_data() == 3

    new_file = csv_file.with_name("new_data.csv")

    new_file.write_text(
        "price,count,add_cost,company,product\n"
        "500,20,100,Amazon,ThinkPad\n",
        encoding="utf-8",
    )

    importer = DataImporter(database, new_file)
    assert importer.import_data() == 1

    with closing(database.connect()) as connection:
        count = connection.execute(
            "SELECT COUNT(*) FROM sales"
        ).fetchone()[0]

    assert count == 4