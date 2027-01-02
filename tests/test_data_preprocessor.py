import pandas as pd
import pytest

from src.data_preprocessor import DataPreprocessor


def test_fit(price_data: pd.DataFrame) -> None:
    preprocessor = DataPreprocessor()
    preprocessor.fit(price_data)

    assert preprocessor.global_mean == 350
    assert preprocessor.global_sum == 2100
    assert preprocessor.global_count == 6

    assert len(preprocessor.company_stats) == 3
    assert len(preprocessor.product_stats) == 1


def test_fit_empty_data() -> None:
    preprocessor = DataPreprocessor()

    with pytest.raises(ValueError):
        preprocessor.fit(pd.DataFrame())


def test_transform_without_fit(
    price_data: pd.DataFrame,
) -> None:
    preprocessor = DataPreprocessor()

    with pytest.raises(RuntimeError):
        preprocessor.transform(price_data)


def test_historical_price(
    price_data: pd.DataFrame,
) -> None:
    preprocessor = DataPreprocessor()
    preprocessor.fit(price_data)

    result = preprocessor.transform(price_data)

    amazon = result[result["company"] == "Amazon"]

    assert amazon["historical_price"].eq(150).all()


def test_competitor_price(
    price_data: pd.DataFrame,
) -> None:
    preprocessor = DataPreprocessor()
    preprocessor.fit(price_data)

    result = preprocessor.transform(price_data)

    amazon = result[result["company"] == "Amazon"]

    assert amazon["competitor_price"].eq(450).all()


def test_price_difference_percent(
    price_data: pd.DataFrame,
) -> None:
    preprocessor = DataPreprocessor()
    preprocessor.fit(price_data)

    result = preprocessor.transform(price_data)

    amazon = result[result["company"] == "Amazon"]

    assert amazon["price_difference_percent"].tolist() == (
        pytest.approx([-66.6666667, -66.6666667])
    )


def test_training_excludes_own_price(
    price_data: pd.DataFrame,
) -> None:
    preprocessor = DataPreprocessor()
    preprocessor.fit(price_data)

    result = preprocessor.transform(
        price_data,
        training=True,
    )

    amazon = result[result["company"] == "Amazon"]

    assert amazon["historical_price"].tolist() == [
        200.0,
        100.0,
    ]


def test_unknown_company_and_product(
    price_data: pd.DataFrame,
) -> None:
    preprocessor = DataPreprocessor()
    preprocessor.fit(price_data)

    new_data = pd.DataFrame(
        {
            "company": ["Unknown"],
            "product": ["Unknown"],
            "count": [10],
            "add_cost": [20],
        }
    )

    result = preprocessor.transform(new_data)

    assert result.iloc[0]["historical_price"] == 350
    assert result.iloc[0]["competitor_price"] == 350


def test_prepare_data(
    price_data: pd.DataFrame,
) -> None:
    preprocessor = DataPreprocessor()

    X_train, X_test, y_train, y_test = preprocessor.prepare_data(
        price_data,
        test_size=0.5,
    )

    assert X_train.shape == (3, 7)
    assert X_test.shape == (3, 7)

    assert len(y_train) == 3
    assert len(y_test) == 3

    assert "price" not in X_train.columns
    assert "price" not in X_test.columns

    assert not X_train.isna().any().any()
    assert not X_test.isna().any().any()

    assert preprocessor.global_mean == pytest.approx(y_train.mean())


def test_training_without_competitors(
    price_data: pd.DataFrame,
) -> None:
    data = price_data[price_data["company"] == "Amazon"]

    preprocessor = DataPreprocessor()
    preprocessor.fit(data)

    result = preprocessor.transform(
        data,
        training=True,
    )

    assert result["competitor_price"].tolist() == [
        200.0,
        100.0,
    ]


def test_training_single_record(
    price_data: pd.DataFrame,
) -> None:
    data = price_data.iloc[:1]

    preprocessor = DataPreprocessor()
    preprocessor.fit(data)

    with pytest.raises(ValueError):
        preprocessor.transform(data, training=True)


def test_zero_competitor_price(
    price_data: pd.DataFrame,
) -> None:
    data = price_data.copy()

    data.loc[
        data["company"] != "Amazon",
        "price",
    ] = 0

    preprocessor = DataPreprocessor()
    preprocessor.fit(data)

    result = preprocessor.transform(data)

    amazon = result[result["company"] == "Amazon"]

    assert amazon["competitor_price"].eq(0).all()
    assert amazon["price_difference_percent"].eq(0).all()
