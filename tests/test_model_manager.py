from pathlib import Path

import joblib
import pytest

from src.config import MODEL_VERSION
from src.database.data_repository import DataRepository
from src.database.database import Database
from src.services.data_importer import DataImporter
from src.services.model_manager import ModelManager


def test_initialization(model_manager: ModelManager) -> None:
    assert model_manager.predictor.is_trained is False
    assert model_manager.trained_at is None
    assert model_manager.rows_count == 0
    assert model_manager.metrics == {}
    assert model_manager.data_revision is None


def test_train(model_manager: ModelManager) -> None:
    metrics = model_manager.train()

    assert model_manager.predictor.is_trained
    assert model_manager.trained_at is not None
    assert model_manager.rows_count == 60
    assert model_manager.data_revision is not None
    assert model_manager.model_path.exists()
    assert model_manager.is_current()

    assert "linear_regression" in metrics
    assert "baseline" in metrics


def test_train_empty_database(
    database: Database,
    tmp_path: Path,
) -> None:
    repository = DataRepository(database)

    manager = ModelManager(
        repository,
        tmp_path / "empty_model.joblib",
    )

    with pytest.raises(ValueError):
        manager.train()


def test_save_untrained_model(
    model_manager: ModelManager,
) -> None:
    with pytest.raises(RuntimeError):
        model_manager.save()


def test_load_missing_model(
    model_manager: ModelManager,
) -> None:
    assert model_manager.load() is False


def test_save_and_load(
    model_manager: ModelManager,
) -> None:
    model_manager.train()

    new_manager = ModelManager(
        model_manager.repository,
        model_manager.model_path,
    )

    assert new_manager.load() is True
    assert new_manager.predictor.is_trained
    assert new_manager.is_current()

    assert new_manager.metrics == model_manager.metrics
    assert new_manager.trained_at == model_manager.trained_at
    assert new_manager.rows_count == model_manager.rows_count
    assert new_manager.data_revision == model_manager.data_revision


def test_prediction_after_loading(
    model_manager: ModelManager,
) -> None:
    model_manager.train()

    old_price = model_manager.predict(
        "Amazon",
        "ThinkPad",
        100,
        500,
    )

    new_manager = ModelManager(
        model_manager.repository,
        model_manager.model_path,
    )

    new_price = new_manager.predict(
        "Amazon",
        "ThinkPad",
        100,
        500,
    )

    assert new_price == pytest.approx(old_price)


def test_ensure_model_first_training(
    model_manager: ModelManager,
) -> None:
    assert model_manager.ensure_model() is True
    assert model_manager.is_current()


def test_ensure_model_already_trained(
    model_manager: ModelManager,
) -> None:
    model_manager.ensure_model()

    trained_at = model_manager.trained_at

    assert model_manager.ensure_model() is False
    assert model_manager.trained_at == trained_at


def test_ensure_model_load_existing(
    model_manager: ModelManager,
) -> None:
    model_manager.train()

    new_manager = ModelManager(
        model_manager.repository,
        model_manager.model_path,
    )

    assert new_manager.ensure_model() is False
    assert new_manager.trained_at == model_manager.trained_at


def test_model_version_mismatch(
    model_manager: ModelManager,
) -> None:
    model_manager.train()

    data = joblib.load(model_manager.model_path)
    data["model_version"] = MODEL_VERSION + 1

    joblib.dump(data, model_manager.model_path)

    new_manager = ModelManager(
        model_manager.repository,
        model_manager.model_path,
    )

    assert new_manager.load() is False
    assert new_manager.ensure_model() is True


def test_corrupted_model(
    model_manager: ModelManager,
) -> None:
    model_manager.model_path.write_bytes(b"")

    assert model_manager.load() is False
    assert model_manager.ensure_model() is True
    assert model_manager.is_current()


def test_deleted_model(
    model_manager: ModelManager,
) -> None:
    model_manager.train()
    model_manager.model_path.unlink()

    assert model_manager.is_current() is False
    assert model_manager.ensure_model() is True
    assert model_manager.model_path.exists()


def test_retraining_after_import(
    model_manager: ModelManager,
    tmp_path: Path,
) -> None:
    model_manager.train()

    old_revision = model_manager.data_revision
    old_trained_at = model_manager.trained_at

    new_csv = tmp_path / "new_data.csv"

    new_csv.write_text(
        "price,count,add_cost,company,product\n" "8000,700,500,Amazon,ThinkPad\n",
        encoding="utf-8",
    )

    importer = DataImporter(
        model_manager.repository.database,
        new_csv,
    )

    assert importer.import_data() == 1
    assert model_manager.is_current() is False
    assert model_manager.ensure_model() is True

    assert model_manager.rows_count == 61
    assert model_manager.data_revision != old_revision
    assert model_manager.trained_at != old_trained_at
    assert model_manager.is_current()

    assert importer.import_data() == 0
    assert model_manager.ensure_model() is False


def test_predict(model_manager: ModelManager) -> None:
    price = model_manager.predict(
        "Amazon",
        "ThinkPad",
        100,
        500,
    )

    assert isinstance(price, float)
    assert price >= 0
    assert model_manager.is_current()


@pytest.mark.parametrize(
    "company,product,count,add_cost",
    [
        ("", "ThinkPad", 100, 500),
        ("Amazon", "", 100, 500),
        ("   ", "ThinkPad", 100, 500),
        ("Amazon", "ThinkPad", -100, 500),
        ("Amazon", "ThinkPad", 100, -500),
    ],
)
def test_invalid_prediction_parameters(
    model_manager: ModelManager,
    company: str,
    product: str,
    count: int,
    add_cost: int,
) -> None:
    with pytest.raises(ValueError):
        model_manager.predict(
            company,
            product,
            count,
            add_cost,
        )


def test_get_model_info(
    model_manager: ModelManager,
) -> None:
    model_manager.train()

    info = model_manager.get_model_info()

    assert info["is_trained"] is True
    assert info["is_current"] is True
    assert info["rows_count"] == 60
    assert info["model_version"] == MODEL_VERSION
    assert info["trained_at"] is not None
    assert info["data_revision"] is not None
    assert info["metrics"] == model_manager.metrics
