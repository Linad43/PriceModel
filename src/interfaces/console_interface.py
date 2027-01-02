import os
from pathlib import Path
from time import perf_counter
from typing import cast

from src.config import CSV_PATH
from src.database.data_repository import DataRepository
from src.services.data_importer import DataImporter
from src.services.model_manager import ModelManager


class ConsoleInterface:
    """Консольный интерфейс приложения."""

    def __init__(
        self,
        repository: DataRepository,
        model_manager: ModelManager,
    ) -> None:
        self.repository = repository
        self.model_manager = model_manager

    @staticmethod
    def clear_screen() -> None:
        """Очищает экран терминала."""
        os.system("cls" if os.name == "nt" else "clear")

    @staticmethod
    def pause() -> None:
        """Ожидает подтверждения пользователя."""
        input("\nНажмите Enter для продолжения...")

    @staticmethod
    def show_header(title: str) -> None:
        """Отображает заголовок раздела."""
        print("=" * 50)
        print(title.center(50))
        print("=" * 50)
        print()

    def show_menu(
        self,
        title: str,
        options: dict,
        exit_label: str = "Назад",
    ) -> None:
        """Отображает меню и обрабатывает выбор."""

        while True:
            self.clear_screen()
            self.show_header(title)

            for number, (label, action) in options.items():
                print(f"{number}. {label}")

            print(f"\n0. {exit_label}")

            choice = input("\nВыберите действие: ").strip()

            if choice == "0":
                return

            if choice not in options:
                print("\nНекорректный выбор.")
                self.pause()
                continue

            action = options[choice][1]

            self.clear_screen()
            action()

    def run(self) -> None:
        """Запускает главное меню приложения."""

        options = {
            "1": (
                "Прогнозирование цены",
                self.prediction_menu,
            ),
            "2": (
                "Аналитика рынка",
                self.analytics_menu,
            ),
            "3": (
                "Управление данными",
                self.data_menu,
            ),
            "4": (
                "Информация о модели",
                self.model_menu,
            ),
        }

        self.show_menu(
            "PriceModel — Главное меню",
            options,
            exit_label="Выход",
        )

        self.clear_screen()
        print("Программа завершена.")

    def prediction_menu(self) -> None:
        """Меню прогнозирования."""

        options = {
            "1": (
                "Рассчитать цену товара",
                self.calculate_price,
            ),
        }

        self.show_menu(
            "Прогнозирование цены",
            options,
        )

    def data_menu(self) -> None:
        """Меню управления данными."""

        options = {
            "1": (
                "Импорт CSV-файла",
                self.import_csv,
            ),
            "2": (
                "Информация о базе данных",
                self.show_database_info,
            ),
            "3": (
                "Переобучить модель",
                self.retrain_model,
            ),
        }

        self.show_menu(
            "Управление данными",
            options,
        )

    def model_menu(self) -> None:
        """Меню информации о модели."""

        options = {
            "1": (
                "Состояние модели",
                self.show_model_status,
            ),
            "2": (
                "Метрики качества",
                self.show_model_metrics,
            ),
        }

        self.show_menu(
            "Информация о модели",
            options,
        )

    def select_item(
        self,
        title: str,
        items: list[str],
    ) -> str | None:
        """Предоставляет выбор элемента из списка."""

        while True:
            self.clear_screen()
            self.show_header(title)

            if not items:
                print("Нет доступных данных.")
                self.pause()
                return None

            for number, item in enumerate(items, start=1):
                print(f"{number}. {item}")

            print("\n0. Назад")

            choice = input("\nВыберите номер: ").strip()

            try:
                number = int(choice)
            except ValueError:
                print("\nВведите целое число.")
                self.pause()
                continue

            if number == 0:
                return None

            if 1 <= number <= len(items):
                return items[number - 1]

            print("\nНекорректный номер.")
            self.pause()

    def select_company(self) -> str | None:
        """Предоставляет выбор компании."""

        return self.select_item(
            "Выбор компании",
            self.repository.get_companies(),
        )

    def select_product(self) -> str | None:
        """Предоставляет выбор товара."""

        return self.select_item(
            "Выбор товара",
            self.repository.get_products(),
        )

    @staticmethod
    def input_integer(
        prompt: str,
        minimum: int = 0,
    ) -> int | None:
        """Запрашивает целое число у пользователя."""

        while True:
            value = input(prompt).strip()

            if value.lower() == "q":
                return None

            try:
                number = int(value)
            except ValueError:
                print("Необходимо ввести целое число.")
                continue

            if number < minimum:
                print(f"Число должно быть не меньше {minimum}.")
                continue

            return number

    @staticmethod
    def format_number(
        value: int | float | None,
        decimals: int = 2,
    ) -> str:
        """Форматирует число для отображения."""

        if value is None:
            return "Нет данных"

        return f"{value:,.{decimals}f}".replace(",", " ").replace(".", ",")

    def calculate_price(self) -> None:
        """Запрашивает параметры и прогнозирует цену."""

        company = self.select_company()

        if company is None:
            return

        product = self.select_product()

        if product is None:
            return

        self.clear_screen()
        self.show_header("Прогнозирование цены")

        print(f"Компания: {company}")
        print(f"Товар: {product}")
        print("\nДля отмены введите q.\n")

        count = self.input_integer(
            "Количество продаж: ",
        )

        if count is None:
            return

        add_cost = self.input_integer(
            "Затраты на продвижение: ",
        )

        if add_cost is None:
            return

        print("\nВыполняется расчёт...")

        try:
            price = self.model_manager.predict(
                company=company,
                product=product,
                count=count,
                add_cost=add_cost,
            )

            statistics = self.repository.get_price_statistics(
                company,
                product,
            )

        except Exception as error:
            print(f"\nОшибка прогнозирования: {error}")
            self.pause()
            return

        self.clear_screen()
        self.show_header("Результат прогнозирования")

        print(f"Компания: {company}")
        print(f"Товар: {product}")

        print(
            "Количество продаж:",
            self.format_number(count, 0),
        )

        print(
            "Затраты на продвижение:",
            self.format_number(add_cost, 0),
        )

        print("\n" + "-" * 50)

        print(
            "Историческая цена:",
            self.format_number(statistics["historical_price"]),
        )

        print(
            "Средняя цена конкурентов:",
            self.format_number(statistics["competitor_price"]),
        )

        difference = statistics["price_difference_percent"]

        if difference is not None:
            print(
                "Разница исторических цен:",
                f"{self.format_number(difference)}%",
            )
        else:
            print("Разница исторических цен: Нет данных")

        print("-" * 50)

        print(
            "\nПрогнозируемая цена:",
            self.format_number(price),
        )

        print(
            "\nМодель актуальна:",
            "Да" if self.model_manager.is_current() else "Нет",
        )

        self.pause()

    def show_price_statistics(self) -> None:
        """Отображает статистику цен компании и конкурентов."""

        company = self.select_company()

        if company is None:
            return

        product = self.select_product()

        if product is None:
            return

        self.clear_screen()
        self.show_header("Статистика цен")

        statistics = self.repository.get_price_statistics(
            company,
            product,
        )

        print(f"Компания: {company}")
        print(f"Товар: {product}")

        print("\n=== Цены компании ===\n")

        print(
            "Средняя цена:",
            self.format_number(statistics["historical_price"]),
        )

        print(
            "Минимальная цена:",
            self.format_number(statistics["historical_min_price"]),
        )

        print(
            "Максимальная цена:",
            self.format_number(statistics["historical_max_price"]),
        )

        print("\n=== Цены конкурентов ===\n")

        print(
            "Средняя цена:",
            self.format_number(statistics["competitor_price"]),
        )

        print(
            "Минимальная цена:",
            self.format_number(statistics["competitor_min_price"]),
        )

        print(
            "Максимальная цена:",
            self.format_number(statistics["competitor_max_price"]),
        )

        print("\n=== Общая статистика рынка ===\n")

        print(
            "Минимальная цена:",
            self.format_number(statistics["market_min_price"]),
        )

        print(
            "Максимальная цена:",
            self.format_number(statistics["market_max_price"]),
        )

        print("\n=== Сравнение ===\n")

        difference = statistics["price_difference"]
        percent = statistics["price_difference_percent"]

        print(
            "Разница в цене:",
            self.format_number(difference),
        )

        if percent is not None:
            print(
                "Разница в процентах:",
                f"{self.format_number(percent)}%",
            )
        else:
            print("Разница в процентах: Нет данных")

        if difference is None:
            print("\nНедостаточно данных для сравнения.")
        elif difference > 0:
            print("\nЦена компании выше средней цены конкурентов.")
        elif difference < 0:
            print("\nЦена компании ниже средней цены конкурентов.")
        else:
            print("\nСредние цены совпадают.")

        self.pause()

    def show_competitors(self) -> None:
        """Отображает сравнительную таблицу конкурентов."""

        company = self.select_company()

        if company is None:
            return

        product = self.select_product()

        if product is None:
            return

        self.clear_screen()
        self.show_header("Сравнение с конкурентами")

        competitors = self.repository.get_competitor_prices(
            company,
            product,
        )

        statistics = self.repository.get_price_statistics(
            company,
            product,
        )

        print(f"Компания: {company}")
        print(f"Товар: {product}")

        print(
            "\nСредняя цена компании:",
            self.format_number(statistics["historical_price"]),
        )

        if competitors.empty:
            print("\nКонкуренты не найдены.")
            self.pause()
            return

        print("\n" + "-" * 85)

        print(f"{'Компания':<15}" f"{'Средняя цена':>18}" f"{'Мин. цена':>16}" f"{'Макс. цена':>16}" f"{'Записей':>12}")

        print("-" * 85)

        for row in competitors.itertuples(index=False):
            average = self.format_number(cast(float, row.average_price))

            minimum = self.format_number(cast(int, row.min_price))

            maximum = self.format_number(cast(int, row.max_price))

            records = self.format_number(cast(int, row.records_count), 0)

            print(f"{row.company:<15}" f"{average:>18}" f"{minimum:>16}" f"{maximum:>16}" f"{records:>12}")

        print("-" * 85)

        print(f"\nКоличество конкурентов: {len(competitors)}")

        self.pause()

    def show_items(
        self,
        title: str,
        items: list[str],
    ) -> None:
        """Отображает список элементов."""

        self.clear_screen()
        self.show_header(title)

        if not items:
            print("Нет доступных данных.")
        else:
            for number, item in enumerate(items, start=1):
                print(f"{number}. {item}")

        print(f"\nВсего: {len(items)}")

        self.pause()

    def show_companies(self) -> None:
        """Отображает список компаний."""

        self.show_items(
            "Список компаний",
            self.repository.get_companies(),
        )

    def show_products(self) -> None:
        """Отображает список товаров."""

        self.show_items(
            "Список товаров",
            self.repository.get_products(),
        )

    def analytics_menu(self) -> None:
        """Меню аналитики рынка."""

        options = {
            "1": (
                "Статистика цен товара",
                self.show_price_statistics,
            ),
            "2": (
                "Сравнение с конкурентами",
                self.show_competitors,
            ),
            "3": (
                "Список компаний",
                self.show_companies,
            ),
            "4": (
                "Список товаров",
                self.show_products,
            ),
        }

        self.show_menu(
            "Аналитика рынка",
            options,
        )

    def _select_csv_path(self) -> Path | None:
        """Получает и проверяет путь к CSV-файлу."""

        print("Введите путь к CSV-файлу.")
        print("Enter — использовать стандартный файл.")
        print("0 — отмена.")
        print(f"\nСтандартный файл: {CSV_PATH}")

        value = input("\nПуть: ").strip()

        if value == "0":
            return None

        if value:
            file_path = Path(value.strip("\"'")).expanduser()
        else:
            file_path = CSV_PATH

        if not file_path.is_file():
            print("\nФайл не найден.")
            self.pause()
            return None

        if file_path.suffix.lower() != ".csv":
            print("\nНеобходимо выбрать CSV-файл.")
            self.pause()
            return None

        return file_path

    def _update_model_after_import(self) -> None:
        """Проверяет актуальность модели после импорта данных."""

        print("\nПроверка актуальности модели...")

        try:
            if self.model_manager.ensure_model():
                print("Модель успешно обновлена.")
            else:
                print("Модель уже актуальна.")

        except Exception as error:
            print(f"\nОшибка обучения модели: {error}")
            print("Импортированные данные сохранены в базе.")

    def import_csv(self) -> None:
        """Импортирует данные из CSV-файла."""

        self.clear_screen()
        self.show_header("Импорт CSV-файла")

        file_path = self._select_csv_path()

        if file_path is None:
            return

        print("\nВыполняется импорт...")

        start = perf_counter()

        try:
            importer = DataImporter(
                self.repository.database,
                file_path,
            )

            imported = importer.import_data()

        except Exception as error:
            print(f"\nОшибка импорта: {error}")
            self.pause()
            return

        elapsed = perf_counter() - start

        print(
            "\nДобавлено записей:",
            self.format_number(imported, 0),
        )

        print(f"Время импорта: {elapsed:.2f} сек.")

        if imported == 0:
            print("\nФайл уже импортирован или не содержит записей.")
        else:
            print("\nОбнаружены новые данные.")

        self._update_model_after_import()

        self.pause()

    # def import_csv(self) -> None:
    #     """Импортирует данные из CSV-файла."""
    #
    #     self.clear_screen()
    #     self.show_header("Импорт CSV-файла")
    #
    #     print("Введите путь к CSV-файлу.")
    #     print("Enter — использовать стандартный файл.")
    #     print("0 — отмена.")
    #     print(f"\nСтандартный файл: {CSV_PATH}")
    #
    #     value = input("\nПуть: ").strip()
    #
    #     if value == "0":
    #         return
    #
    #     if value:
    #         file_path = Path(value.strip("\"'")).expanduser()
    #     else:
    #         file_path = CSV_PATH
    #
    #     if not file_path.is_file():
    #         print("\nФайл не найден.")
    #         self.pause()
    #         return
    #
    #     if file_path.suffix.lower() != ".csv":
    #         print("\nНеобходимо выбрать CSV-файл.")
    #         self.pause()
    #         return
    #
    #     print("\nВыполняется импорт...")
    #
    #     start = perf_counter()
    #
    #     try:
    #         importer = DataImporter(
    #             self.repository.database,
    #             file_path,
    #         )
    #
    #         imported = importer.import_data()
    #
    #     except Exception as error:
    #         print(f"\nОшибка импорта: {error}")
    #         self.pause()
    #         return
    #
    #     elapsed = perf_counter() - start
    #
    #     print(
    #         "\nДобавлено записей:",
    #         self.format_number(imported, 0),
    #     )
    #
    #     print(f"Время импорта: {elapsed:.2f} сек.")
    #
    #     if imported == 0:
    #         print("\nФайл уже импортирован или не содержит записей.")
    #     else:
    #         print("\nОбнаружены новые данные.")
    #
    #     print("\nПроверка актуальности модели...")
    #
    #     try:
    #         if self.model_manager.ensure_model():
    #             print("Модель успешно обновлена.")
    #         else:
    #             print("Модель уже актуальна.")
    #
    #     except Exception as error:
    #         print(f"\nОшибка обучения модели: {error}")
    #         print("Импортированные данные сохранены в базе.")
    #
    #     self.pause()

    def show_database_info(self) -> None:
        """Отображает информацию о базе данных."""

        self.clear_screen()
        self.show_header("Информация о базе данных")

        database = self.repository.database

        companies = self.repository.get_companies()
        products = self.repository.get_products()
        sales_count = self.repository.get_sales_count()
        history = self.repository.get_import_history()

        print("Тип базы данных: SQLite")
        print(f"Расположение: {database.db_path}")

        if database.db_path.exists():
            size = database.db_path.stat().st_size
            size_mb = size / (1024**2)

            print(
                "Размер базы данных:",
                f"{self.format_number(size_mb)} МБ",
            )

        print("\n=== Содержимое базы данных ===\n")

        print(
            "Количество записей:",
            self.format_number(sales_count, 0),
        )

        print(f"Количество компаний: {len(companies)}")
        print(f"Количество товаров: {len(products)}")
        print(f"Импортировано файлов: {len(history)}")

        print("\n=== История импорта ===\n")

        if history.empty:
            print("История импорта отсутствует.")
        else:
            for number, row in enumerate(
                history.itertuples(index=False),
                start=1,
            ):
                print(f"{number}. {row.file_name}")
                print(f"   Дата: {row.imported_at} UTC")
                print(
                    "   Записей:",
                    self.format_number(cast(int, row.rows_count), 0),
                )
                print()

        self.pause()

    def retrain_model(self) -> None:
        """Выполняет принудительное переобучение."""

        self.clear_screen()
        self.show_header("Переобучение модели")

        print(
            "Количество записей:",
            self.format_number(
                self.repository.get_sales_count(),
                0,
            ),
        )

        print("\nМодель будет обучена заново.")
        print("\n1. Начать обучение")
        print("0. Назад")

        choice = input("\nВыберите действие: ").strip()

        if choice == "0":
            return

        if choice != "1":
            print("\nНекорректный выбор.")
            self.pause()
            return

        print("\nВыполняется обучение...")

        start = perf_counter()

        try:
            metrics = self.model_manager.train()

        except Exception as error:
            print(f"\nОшибка обучения: {error}")
            self.pause()
            return

        elapsed = perf_counter() - start

        print("\nМодель успешно обучена и сохранена.")
        print(f"Время обучения: {elapsed:.2f} сек.")

        print(
            "Обработано записей:",
            self.format_number(
                self.model_manager.rows_count,
                0,
            ),
        )

        print("\n=== Метрики качества ===\n")

        self.print_metrics(metrics)

        self.pause()

    def show_model_status(self) -> None:
        """Отображает текущее состояние модели."""

        self.clear_screen()
        self.show_header("Состояние модели")

        info = self.model_manager.get_model_info()
        model_path = self.model_manager.model_path

        print("Алгоритм: Linear Regression")
        print("Библиотека: scikit-learn")
        print(f"Версия модели: {info['model_version']}")

        print("\n=== Состояние ===\n")

        print(
            "Модель обучена:",
            "Да" if info["is_trained"] else "Нет",
        )

        print(
            "Модель актуальна:",
            "Да" if info["is_current"] else "Нет",
        )

        print(
            "Файл модели существует:",
            "Да" if model_path.is_file() else "Нет",
        )

        print("\n=== Информация об обучении ===\n")

        print(
            "Дата обучения:",
            info["trained_at"] or "Модель не обучена",
        )

        print(
            "Количество записей при обучении:",
            self.format_number(info["rows_count"], 0),
        )

        print(
            "Записей в базе данных:",
            self.format_number(
                self.repository.get_sales_count(),
                0,
            ),
        )

        print("\n=== Хранение модели ===\n")

        print(f"Файл: {model_path}")

        if model_path.is_file():
            size_kb = model_path.stat().st_size / 1024

            print(
                "Размер файла:",
                f"{self.format_number(size_kb)} КБ",
            )

        if not info["is_trained"]:
            print("\nМодель ещё не обучена.")

        elif not info["is_current"]:
            print("\nМодель требует обновления.")

        else:
            print("\nМодель готова к прогнозированию.")

        self.pause()

    def print_metrics(self, metrics: dict) -> None:
        """Отображает сравнительную таблицу метрик."""

        if not metrics:
            print("Метрики качества отсутствуют.")
            return

        linear = metrics.get("linear_regression", {})
        baseline = metrics.get("baseline", {})

        print("-" * 55)

        print(f"{'Метрика':<10}" f"{'Linear Regression':>23}" f"{'Baseline':>22}")

        print("-" * 55)

        for name in ("mae", "rmse", "r2"):
            linear_value = self.format_number(
                linear.get(name),
                6,
            )

            baseline_value = self.format_number(
                baseline.get(name),
                6,
            )

            print(f"{name.upper():<10}" f"{linear_value:>23}" f"{baseline_value:>22}")

        print("-" * 55)

    def show_model_metrics(self) -> None:
        """Отображает метрики качества модели."""

        self.clear_screen()
        self.show_header("Метрики качества")

        info = self.model_manager.get_model_info()

        if not info["is_trained"]:
            print("Модель ещё не обучена.")
            self.pause()
            return

        print(
            "Количество записей при обучении:",
            self.format_number(info["rows_count"], 0),
        )

        print(f"Дата обучения: {info['trained_at']}")

        print()

        self.print_metrics(info["metrics"])

        print("\n=== Описание метрик ===\n")

        print("MAE — средняя абсолютная ошибка.")
        print("RMSE — корень из средней квадратичной ошибки.")
        print("R2 — коэффициент детерминации.")

        print("\nДля MAE и RMSE меньшее значение лучше.")
        print("Для R2 большее значение лучше.")

        if not info["is_current"]:
            print("\nВнимание: метрики относятся " "к предыдущей версии данных.")

        self.pause()
