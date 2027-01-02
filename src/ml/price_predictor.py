import numpy as np
import pandas as pd
from numpy.typing import NDArray
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


class PricePredictor:
    """Модель прогнозирования стоимости товаров."""

    CATEGORICAL_FEATURES = [
        "company",
        "product",
    ]

    NUMERICAL_FEATURES = [
        "count",
        "add_cost",
        "historical_price",
        "competitor_price",
        "price_difference_percent",
    ]

    def __init__(self) -> None:
        self.model = self._create_model()

        self.baseline = DummyRegressor(
            strategy="mean",
        )

        self.is_trained = False

    def _create_model(self) -> Pipeline:
        """Создаёт конвейер обработки и обучения."""
        preprocessor = ColumnTransformer(
            transformers=[
                (
                    "categorical",
                    OneHotEncoder(
                        handle_unknown="ignore",
                    ),
                    self.CATEGORICAL_FEATURES,
                ),
                (
                    "numerical",
                    StandardScaler(),
                    self.NUMERICAL_FEATURES,
                ),
            ]
        )

        return Pipeline(
            steps=[
                ("preprocessor", preprocessor),
                ("regressor", LinearRegression()),
            ]
        )

    def train(
        self,
        X_train: pd.DataFrame,
        y_train: pd.Series,
    ) -> None:
        """Обучает основную и базовую модели."""
        if X_train.empty or y_train.empty:
            raise ValueError("Обучающая выборка пуста.")

        self.is_trained = False

        self.model.fit(X_train, y_train)
        self.baseline.fit(X_train, y_train)

        self.is_trained = True

    def predict(self, data: pd.DataFrame) -> NDArray[np.float64]:
        """Прогнозирует цены товаров."""
        if not self.is_trained:
            raise RuntimeError("Модель ещё не обучена.")

        predictions = self.model.predict(data)

        return np.asarray(np.maximum(predictions, 0), dtype=np.float64)

    @staticmethod
    def _calculate_metrics(
        actual: pd.Series,
        predicted: np.ndarray,
    ) -> dict[str, float]:
        """Рассчитывает метрики качества."""
        return {
            "mae": float(mean_absolute_error(actual, predicted)),
            "rmse": float(np.sqrt(mean_squared_error(actual, predicted))),
            "r2": float(r2_score(actual, predicted)),
        }

    def evaluate(
        self,
        X_test: pd.DataFrame,
        y_test: pd.Series,
    ) -> dict[str, dict[str, float]]:
        """Оценивает качество обеих моделей."""
        predictions = self.predict(X_test)

        baseline_predictions = self.baseline.predict(X_test)

        return {
            "linear_regression": self._calculate_metrics(
                y_test,
                predictions,
            ),
            "baseline": self._calculate_metrics(
                y_test,
                baseline_predictions,
            ),
        }
