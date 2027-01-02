import pandas as pd
from sklearn.model_selection import KFold, train_test_split


class DataPreprocessor:
    """Подготавливает данные для обучения модели."""

    FEATURES = [
        "company",
        "product",
        "count",
        "add_cost",
        "historical_price",
        "competitor_price",
        "price_difference_percent",
    ]

    TARGET = "price"

    def __init__(self) -> None:
        self.company_stats = pd.DataFrame()
        self.product_stats = pd.DataFrame()

        self.global_mean: float | None = None
        self.global_sum: float = 0.0
        self.global_count: int = 0

    def fit(self, data: pd.DataFrame) -> None:
        """Рассчитывает статистику обучающих данных."""
        if data.empty:
            raise ValueError("Обучающая выборка пуста.")

        self.global_mean = float(data["price"].mean())
        self.global_sum = float(data["price"].sum())
        self.global_count = len(data)

        self.company_stats = (
            data.groupby(["company", "product"])["price"]
            .agg(company_sum="sum", company_count="count")
            .reset_index()
        )

        self.product_stats = (
            data.groupby("product")["price"]
            .agg(product_sum="sum", product_count="count")
            .reset_index()
        )

    def transform(
        self,
        data: pd.DataFrame,
        training: bool = False,
    ) -> pd.DataFrame:
        """Добавляет исторические цены и цены конкурентов."""
        if self.global_mean is None:
            raise RuntimeError("Сначала вызовите метод fit().")

        result = data.merge(
            self.company_stats,
            on=["company", "product"],
            how="left",
        )

        result = result.merge(
            self.product_stats,
            on="product",
            how="left",
        )

        columns = [
            "company_sum",
            "company_count",
            "product_sum",
            "product_count",
        ]

        result[columns] = result[columns].fillna(0)

        # Расчёт средней цены конкурентов.
        competitor_sum = result["product_sum"] - result["company_sum"]

        competitor_count = result["product_count"] - result["company_count"]

        result["competitor_price"] = competitor_sum / competitor_count.replace(
            0, float("nan")
        )

        # Расчёт исторической цены компании.
        historical_sum = result["company_sum"]
        historical_count = result["company_count"]

        if training:
            historical_sum = historical_sum - result["price"]
            historical_count = historical_count - 1

        result["historical_price"] = historical_sum / historical_count.replace(
            0, float("nan")
        )

        # Резервная цена при отсутствии статистики.
        fallback_price = self.global_mean

        if training:
            if self.global_count <= 1:
                raise ValueError("Недостаточно данных для обучения.")

            fallback_price = (self.global_sum - result["price"]) / (
                self.global_count - 1
            )

        result["competitor_price"] = result["competitor_price"].fillna(fallback_price)

        result["historical_price"] = result["historical_price"].fillna(
            result["competitor_price"]
        )

        # Расчёт процентной разницы цен.
        result["price_difference_percent"] = (
            (result["historical_price"] - result["competitor_price"])
            / result["competitor_price"].replace(0, float("nan"))
            * 100
        ).fillna(0)

        return result.drop(columns=columns)

    def prepare_data(
        self,
        data: pd.DataFrame,
        test_size: float = 0.2,
        random_state: int = 42,
    ) -> tuple[
        pd.DataFrame,
        pd.DataFrame,
        pd.Series,
        pd.Series,
    ]:
        """Разделяет данные и формирует признаки."""
        train_data, test_data = train_test_split(
            data,
            test_size=test_size,
            random_state=random_state,
        )

        if len(train_data) < 3:
            raise ValueError("Недостаточно данных для обучения.")

        kfold = KFold(
            n_splits=3,
            shuffle=True,
            random_state=random_state,
        )

        prepared_parts = []

        for reference_idx, target_idx in kfold.split(train_data):
            reference_data = train_data.iloc[reference_idx]
            target_data = train_data.iloc[target_idx]

            self.fit(reference_data)

            prepared_parts.append(self.transform(target_data))

        prepared_train = pd.concat(
            prepared_parts,
            ignore_index=True,
        )

        self.fit(train_data)

        prepared_test = self.transform(test_data)

        return (
            prepared_train[self.FEATURES],
            prepared_test[self.FEATURES],
            prepared_train[self.TARGET],
            prepared_test[self.TARGET],
        )
