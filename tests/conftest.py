from pathlib import Path

import pytest

from src.database import Database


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
        "price,count,add_cost,company,product\n"
        "75627,773,3260,Amazon,ThinkPad\n"
        "31518,707,1134,Apple,PlayStation\n"
        "78779,68,4813,Amazon,ThinkPad\n",
        encoding="utf-8",
    )

    return file_path