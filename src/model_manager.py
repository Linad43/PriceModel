from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd
import pickle
import logging

from src.config import MODEL_PATH, MODEL_VERSION
from src.data_preprocessor import DataPreprocessor
from src.data_repository import DataRepository
from src.price_predictor import PricePredictor

logger = logging.getLogger(__name__)

class ModelManager:
    """Управляет обучением и хранением модели."""

    def __init__(
        self,
        repository: DataRepository,
        model_path: Path = MODEL_PATH,
    ) -> None:
        self.repository = repository
        self.model_path = model_path

        self.preprocessor = DataPreprocessor()
        self.predictor = PricePredictor()

        self.metrics: dict = {}
        self.trained_at: str | None = None
        self.rows_count = 0
        self.data_revision: str | None = None

    def train(self) -> dict:
        """Обучает модель на актуальных данных."""
        revision = self.repository.get_data_revision()
        data = self.repository.get_sales_data()

        if data.empty:
            raise ValueError(
                "В базе данных отсутствуют записи."
            )

        preprocessor = DataPreprocessor()
        predictor = PricePredictor()

        X_train, X_test, y_train, y_test = (
            preprocessor.prepare_data(data)
        )

        predictor.train(X_train, y_train)

        metrics = predictor.evaluate(
            X_test,
            y_test,
        )

        if revision != self.repository.get_data_revision():
            raise RuntimeError(
                "Данные изменились во время обучения."
            )

        self.preprocessor = preprocessor
        self.predictor = predictor
        self.metrics = metrics
        self.rows_count = len(data)
        self.data_revision = revision

        self.trained_at = datetime.now(
            timezone.utc
        ).isoformat()

        self.save()

        return self.metrics

    def save(self) -> None:
        """Сохраняет модель и метаданные."""
        if not self.predictor.is_trained:
            raise RuntimeError(
                "Нельзя сохранить необученную модель."
            )

        self.model_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        model_data = {
            "model_version": MODEL_VERSION,
            "predictor": self.predictor,
            "preprocessor": self.preprocessor,
            "metrics": self.metrics,
            "trained_at": self.trained_at,
            "rows_count": self.rows_count,
            "data_revision": self.data_revision,
        }

        temporary_path = self.model_path.with_suffix(
            ".tmp"
        )

        try:
            joblib.dump(
                model_data,
                temporary_path,
                compress=3,
            )

            temporary_path.replace(self.model_path)

        finally:
            temporary_path.unlink(missing_ok=True)

    def load(self) -> bool:
        """Загружает ранее сохранённую модель."""
        if not self.model_path.exists():
            return False

        try:
            model_data = joblib.load(self.model_path)

            if model_data["model_version"] != MODEL_VERSION:
                return False

            predictor = model_data["predictor"]
            preprocessor = model_data["preprocessor"]
            metrics = model_data["metrics"]
            trained_at = model_data["trained_at"]
            rows_count = model_data["rows_count"]
            data_revision = model_data["data_revision"]

            if not isinstance(predictor, PricePredictor):
                return False

            if not isinstance(preprocessor, DataPreprocessor):
                return False

            if not predictor.is_trained:
                return False

        except (
                OSError,
                EOFError,
                ValueError,
                TypeError,
                KeyError,
                AttributeError,
                ImportError,
                IndexError,
                pickle.UnpicklingError,
        ) as error:
            logger.warning(
                "Не удалось загрузить модель: %s",
                error,
            )
            return False

        self.predictor = predictor
        self.preprocessor = preprocessor
        self.metrics = metrics
        self.trained_at = trained_at
        self.rows_count = rows_count
        self.data_revision = data_revision

        return True

    def is_current(self) -> bool:
        """Проверяет актуальность обученной модели."""
        if not self.predictor.is_trained:
            return False

        if not self.model_path.exists():
            return False

        if self.rows_count != self.repository.get_sales_count():
            return False

        return (
            self.data_revision
            == self.repository.get_data_revision()
        )

    def ensure_model(self) -> bool:
        """Загружает модель или выполняет обучение."""
        if self.is_current():
            return False

        if self.load() and self.is_current():
            return False

        self.train()

        return True

    def predict(
        self,
        company: str,
        product: str,
        count: int,
        add_cost: int,
    ) -> float:
        """Прогнозирует цену по входным параметрам."""
        if not company.strip() or not product.strip():
            raise ValueError(
                "Компания и товар должны быть указаны."
            )

        if count < 0 or add_cost < 0:
            raise ValueError(
                "Числовые параметры не могут быть отрицательными."
            )

        self.ensure_model()

        data = pd.DataFrame(
            {
                "company": [company.strip()],
                "product": [product.strip()],
                "count": [count],
                "add_cost": [add_cost],
            }
        )

        features = self.preprocessor.transform(data)

        features = features[
            self.preprocessor.FEATURES
        ]

        prediction = self.predictor.predict(features)

        return float(prediction[0])

    def get_model_info(self) -> dict:
        """Возвращает информацию о модели."""
        return {
            "is_trained": self.predictor.is_trained,
            "is_current": self.is_current(),
            "trained_at": self.trained_at,
            "rows_count": self.rows_count,
            "metrics": self.metrics,
            "data_revision": self.data_revision,
            "model_version": MODEL_VERSION,
        }