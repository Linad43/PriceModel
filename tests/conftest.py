from pathlib import Path

import pandas as pd
import pytest

from src.database.data_repository import DataRepository
from src.database.database import Database
from src.interfaces.console_interface import ConsoleInterface
from src.services.data_importer import DataImporter
from src.services.model_manager import ModelManager


@pytest.fixture
def database(tmp_path: Path) -> Database:
    """Создаёт временную базу данных для тестирования."""
    db = Database(tmp_path / "test.db")
    db.initialize()

    return db


@pytest.fixture
def csv_file(tmp_path: Path) -> Path:
    """Создаёт временный CSV с тестовыми данными."""
    file_path = tmp_path / "test_data.csv"

    file_path.write_text(
        "price,count,add_cost,company,product\n" "75627,773,3260,Amazon,ThinkPad\n" "31518,707,1134,Apple,PlayStation\n" "78779,68,4813,Amazon,ThinkPad\n",
        encoding="utf-8",
    )

    return file_path


@pytest.fixture
def repository(
    database: Database,
    csv_file: Path,
) -> DataRepository:
    """Создаёт репозиторий с тестовыми данными."""
    importer = DataImporter(database, csv_file)
    importer.import_data()

    return DataRepository(database)


@pytest.fixture
def price_data() -> pd.DataFrame:
    """Создаёт данные для проверки расчётов цен."""
    return pd.DataFrame(
        {
            "company": [
                "Amazon",
                "Amazon",
                "Apple",
                "Apple",
                "Intel",
                "Intel",
            ],
            "product": ["ThinkPad"] * 6,
            "price": [100, 200, 300, 400, 500, 600],
            "count": [10, 20, 30, 40, 50, 60],
            "add_cost": [20, 40, 60, 80, 100, 120],
        }
    )


@pytest.fixture
def model_repository(
    database: Database,
    tmp_path: Path,
) -> DataRepository:
    """Создаёт набор данных для тестирования модели."""
    data = pd.DataFrame(
        {
            "company": ["Amazon", "Apple", "Intel"] * 20,
            "product": ["ThinkPad"] * 60,
            "count": list(range(10, 610, 10)),
            "add_cost": [500] * 60,
        }
    )

    data["price"] = 1000 + data["count"] * 10

    file_path = tmp_path / "model_data.csv"

    data.to_csv(file_path, index=False)

    importer = DataImporter(database, file_path)
    importer.import_data()

    return DataRepository(database)


@pytest.fixture
def model_manager(
    model_repository: DataRepository,
    tmp_path: Path,
) -> ModelManager:
    """Создаёт менеджер с временным файлом модели."""
    return ModelManager(
        model_repository,
        tmp_path / "test_model.joblib",
    )


@pytest.fixture
def console_interface(
    model_manager: ModelManager,
    monkeypatch: pytest.MonkeyPatch,
) -> ConsoleInterface:
    """Создаёт интерфейс для тестирования."""

    interface = ConsoleInterface(
        model_manager.repository,
        model_manager,
    )

    monkeypatch.setattr(
        interface,
        "clear_screen",
        lambda: None,
    )

    return interface
