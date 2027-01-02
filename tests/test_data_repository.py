from pathlib import Path

import pandas as pd
import pytest

from src.database.data_repository import DataRepository
from src.database.database import Database
from src.services.data_importer import DataImporter


def test_get_companies(
    repository: DataRepository,
) -> None:
    assert repository.get_companies() == [
        "Amazon",
        "Apple",
    ]


def test_get_products(
    repository: DataRepository,
) -> None:
    assert repository.get_products() == [
        "PlayStation",
        "ThinkPad",
    ]


def test_get_sales_count(
    repository: DataRepository,
) -> None:
    assert repository.get_sales_count() == 3


def test_get_all_sales(
    repository: DataRepository,
) -> None:
    data = repository.get_sales_data()

    assert isinstance(data, pd.DataFrame)
    assert data.shape == (3, 5)


def test_filter_by_company(
    repository: DataRepository,
) -> None:
    data = repository.get_sales_data(company="Amazon")

    assert len(data) == 2
    assert data["company"].eq("Amazon").all()


def test_filter_by_product(
    repository: DataRepository,
) -> None:
    data = repository.get_sales_data(product="ThinkPad")

    assert len(data) == 2
    assert data["product"].eq("ThinkPad").all()


def test_filter_by_company_and_product(
    repository: DataRepository,
) -> None:
    data = repository.get_sales_data(
        company="Apple",
        product="PlayStation",
    )

    assert len(data) == 1
    assert data.iloc[0]["price"] == 31518


def test_unknown_company(
    repository: DataRepository,
) -> None:
    data = repository.get_sales_data(
        company="Unknown",
    )

    assert data.empty


def test_competitor_prices(
    database: Database,
    tmp_path: Path,
    price_data: pd.DataFrame,
) -> None:
    csv_path = tmp_path / "competitors.csv"
    price_data.to_csv(csv_path, index=False)

    DataImporter(database, csv_path).import_data()

    repository = DataRepository(database)

    data = repository.get_competitor_prices(
        company="Amazon",
        product="ThinkPad",
    )

    assert len(data) == 2
    assert "Amazon" not in data["company"].values

    assert data["average_price"].tolist() == [
        350.0,
        550.0,
    ]

    assert data["min_price"].tolist() == [300, 500]
    assert data["max_price"].tolist() == [400, 600]
    assert data["records_count"].tolist() == [2, 2]


def test_price_statistics(
    database: Database,
    tmp_path: Path,
    price_data: pd.DataFrame,
) -> None:
    csv_path = tmp_path / "statistics.csv"
    price_data.to_csv(csv_path, index=False)

    DataImporter(database, csv_path).import_data()

    repository = DataRepository(database)

    statistics = repository.get_price_statistics(
        company="Amazon",
        product="ThinkPad",
    )

    assert statistics["historical_price"] == 150
    assert statistics["historical_min_price"] == 100
    assert statistics["historical_max_price"] == 200

    assert statistics["competitor_price"] == 450
    assert statistics["competitor_min_price"] == 300
    assert statistics["competitor_max_price"] == 600

    assert statistics["market_min_price"] == 100
    assert statistics["market_max_price"] == 600

    assert statistics["price_difference"] == -300

    assert statistics["price_difference_percent"] == (pytest.approx(-66.6666667))


def test_statistics_without_competitors(
    repository: DataRepository,
) -> None:
    statistics = repository.get_price_statistics(
        company="Amazon",
        product="ThinkPad",
    )

    assert statistics["historical_price"] is not None
    assert statistics["competitor_price"] is None
    assert statistics["price_difference"] is None
    assert statistics["price_difference_percent"] is None


def test_statistics_unknown_product(
    repository: DataRepository,
) -> None:
    statistics = repository.get_price_statistics(
        company="Amazon",
        product="Unknown",
    )

    assert all(value is None for value in statistics.values())


def test_statistics_zero_competitor_price(
    database: Database,
    tmp_path: Path,
) -> None:
    csv_path = tmp_path / "zero_price.csv"

    csv_path.write_text(
        "price,count,add_cost,company,product\n" "100,10,20,Amazon,ThinkPad\n" "0,10,20,Apple,ThinkPad\n",
        encoding="utf-8",
    )

    DataImporter(database, csv_path).import_data()

    repository = DataRepository(database)

    statistics = repository.get_price_statistics(
        company="Amazon",
        product="ThinkPad",
    )

    assert statistics["competitor_price"] == 0
    assert statistics["price_difference"] == 100
    assert statistics["price_difference_percent"] is None
