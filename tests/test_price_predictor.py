import numpy as np
import pandas as pd
import pytest

from src.ml.price_predictor import PricePredictor


@pytest.fixture
def model_data() -> tuple[pd.DataFrame, pd.Series]:
    """Создаёт данные с известной зависимостью цен."""
    data = pd.DataFrame(
        {
            "company": ["Amazon"] * 10,
            "product": ["ThinkPad"] * 10,
            "count": list(range(10, 110, 10)),
            "add_cost": [500] * 10,
            "historical_price": [1000] * 10,
            "competitor_price": [1200] * 10,
            "price_difference_percent": [-16.67] * 10,
        }
    )

    target = 1000 + data["count"] * 10

    return data, target


@pytest.fixture
def trained_predictor(model_data) -> PricePredictor:
    """Возвращает обученную модель."""
    X_train, y_train = model_data

    predictor = PricePredictor()
    predictor.train(X_train, y_train)

    return predictor


def test_initialization() -> None:
    predictor = PricePredictor()

    assert predictor.model is not None
    assert predictor.baseline is not None
    assert predictor.is_trained is False


def test_train(model_data) -> None:
    X_train, y_train = model_data

    predictor = PricePredictor()
    predictor.train(X_train, y_train)

    assert predictor.is_trained is True


def test_train_empty_data() -> None:
    predictor = PricePredictor()

    with pytest.raises(ValueError):
        predictor.train(
            pd.DataFrame(),
            pd.Series(dtype=float),
        )


def test_predict_without_training(model_data) -> None:
    X_train, _ = model_data

    predictor = PricePredictor()

    with pytest.raises(RuntimeError):
        predictor.predict(X_train)


def test_predict(
    trained_predictor: PricePredictor,
    model_data,
) -> None:
    X_train, y_train = model_data

    predictions = trained_predictor.predict(X_train)

    assert isinstance(predictions, np.ndarray)
    assert len(predictions) == len(y_train)
    assert predictions == pytest.approx(y_train.to_numpy())


def test_predict_new_data(
    trained_predictor: PricePredictor,
    model_data,
) -> None:
    X_train, _ = model_data

    new_data = X_train.iloc[[0]].copy()
    new_data["count"] = 150

    prediction = trained_predictor.predict(new_data)

    assert prediction[0] == pytest.approx(2500)


def test_predict_unknown_categories(
    trained_predictor: PricePredictor,
    model_data,
) -> None:
    X_train, _ = model_data

    new_data = X_train.iloc[[0]].copy()
    new_data["company"] = "Unknown"
    new_data["product"] = "Unknown"

    prediction = trained_predictor.predict(new_data)

    assert len(prediction) == 1
    assert np.isfinite(prediction).all()


def test_negative_prediction(
    trained_predictor: PricePredictor,
    model_data,
) -> None:
    X_train, _ = model_data

    new_data = X_train.iloc[[0]].copy()
    new_data["count"] = -200

    prediction = trained_predictor.predict(new_data)

    assert prediction[0] == 0


def test_evaluate(
    trained_predictor: PricePredictor,
    model_data,
) -> None:
    X_train, y_train = model_data

    metrics = trained_predictor.evaluate(
        X_train,
        y_train,
    )

    assert "linear_regression" in metrics
    assert "baseline" in metrics

    for model_metrics in metrics.values():
        assert set(model_metrics) == {
            "mae",
            "rmse",
            "r2",
        }

    linear = metrics["linear_regression"]

    assert linear["mae"] == pytest.approx(0, abs=1e-8)
    assert linear["rmse"] == pytest.approx(0, abs=1e-8)
    assert linear["r2"] == pytest.approx(1)


def test_baseline_comparison(
    trained_predictor: PricePredictor,
    model_data,
) -> None:
    X_train, y_train = model_data

    metrics = trained_predictor.evaluate(
        X_train,
        y_train,
    )

    linear = metrics["linear_regression"]
    baseline = metrics["baseline"]

    assert linear["mae"] < baseline["mae"]
    assert linear["rmse"] < baseline["rmse"]
    assert linear["r2"] > baseline["r2"]


def test_calculate_metrics() -> None:
    actual = pd.Series([100, 200, 300])
    predicted = np.array([110, 190, 310])

    metrics = PricePredictor._calculate_metrics(
        actual,
        predicted,
    )

    assert metrics["mae"] == pytest.approx(10)
    assert metrics["rmse"] == pytest.approx(10)
    assert metrics["r2"] == pytest.approx(0.985)


def test_evaluate_without_training(model_data) -> None:
    X_train, y_train = model_data

    predictor = PricePredictor()

    with pytest.raises(RuntimeError):
        predictor.evaluate(X_train, y_train)
