import pytest

from src.console_interface import ConsoleInterface
from src.data_repository import DataRepository


def mock_input(monkeypatch, values):
    """Имитирует последовательность действий пользователя."""

    answers = iter(values)

    monkeypatch.setattr(
        "builtins.input",
        lambda prompt="": next(answers),
    )
@pytest.mark.parametrize(
    "value, decimals, expected",
    [
        (1000, 0, "1 000"),
        (1234.567, 2, "1 234,57"),
        (-123.45, 2, "-123,45"),
        (0, 2, "0,00"),
        (None, 2, "Нет данных"),
    ],
)
def test_format_number(value, decimals, expected):
    assert (
        ConsoleInterface.format_number(value, decimals)
        == expected
    )


def test_show_header(console_interface, capsys):
    console_interface.show_header("Тестовый заголовок")

    output = capsys.readouterr().out

    assert "Тестовый заголовок" in output
    assert "=" * 50 in output


def test_pause(console_interface, monkeypatch):
    mock_input(monkeypatch, [""])

    console_interface.pause()


def test_input_integer(monkeypatch):
    mock_input(monkeypatch, ["500"])

    assert ConsoleInterface.input_integer("Число: ") == 500


def test_input_integer_zero(monkeypatch):
    mock_input(monkeypatch, ["0"])

    assert ConsoleInterface.input_integer("Число: ") == 0


def test_input_integer_cancel(monkeypatch):
    mock_input(monkeypatch, ["q"])

    assert ConsoleInterface.input_integer("Число: ") is None


def test_input_integer_invalid(monkeypatch, capsys):
    mock_input(monkeypatch, ["abc", "-5", "100"])

    result = ConsoleInterface.input_integer("Число: ")

    output = capsys.readouterr().out

    assert result == 100
    assert "Необходимо ввести целое число" in output
    assert "Число должно быть не меньше" in output

def test_select_item(console_interface, monkeypatch):
    mock_input(monkeypatch, ["2"])

    result = console_interface.select_item(
        "Выбор компании",
        ["Amazon", "Apple", "Intel"],
    )

    assert result == "Apple"


def test_select_item_cancel(console_interface, monkeypatch):
    mock_input(monkeypatch, ["0"])

    result = console_interface.select_item(
        "Выбор компании",
        ["Amazon", "Apple"],
    )

    assert result is None


def test_select_item_empty(
    console_interface,
    monkeypatch,
    capsys,
):
    mock_input(monkeypatch, [""])

    result = console_interface.select_item(
        "Выбор компании",
        [],
    )

    output = capsys.readouterr().out

    assert result is None
    assert "Нет доступных данных" in output


def test_select_item_invalid(
    console_interface,
    monkeypatch,
    capsys,
):
    mock_input(
        monkeypatch,
        ["abc", "", "99", "", "1"],
    )

    result = console_interface.select_item(
        "Выбор компании",
        ["Amazon", "Apple"],
    )

    output = capsys.readouterr().out

    assert result == "Amazon"
    assert "Введите целое число" in output
    assert "Некорректный номер" in output


def test_select_company(console_interface, monkeypatch):
    mock_input(monkeypatch, ["1"])

    assert console_interface.select_company() == "Amazon"


def test_select_product(console_interface, monkeypatch):
    mock_input(monkeypatch, ["1"])

    assert console_interface.select_product() == "ThinkPad"
def test_main_menu_exit(
    console_interface,
    monkeypatch,
    capsys,
):
    mock_input(monkeypatch, ["0"])

    console_interface.run()

    output = capsys.readouterr().out

    assert "Главное меню" in output
    assert "Программа завершена" in output


def test_main_menu_invalid_choice(
    console_interface,
    monkeypatch,
    capsys,
):
    mock_input(monkeypatch, ["99", "", "0"])

    console_interface.run()

    output = capsys.readouterr().out

    assert "Некорректный выбор" in output
    assert "Программа завершена" in output


@pytest.mark.parametrize(
    "choice, title",
    [
        ("1", "Прогнозирование цены"),
        ("2", "Аналитика рынка"),
        ("3", "Управление данными"),
        ("4", "Информация о модели"),
    ],
)
def test_submenu_navigation(
    console_interface,
    monkeypatch,
    capsys,
    choice,
    title,
):
    mock_input(monkeypatch, [choice, "0", "0"])

    console_interface.run()

    output = capsys.readouterr().out

    assert title in output
    assert output.count("Главное меню") == 2
    assert "Программа завершена" in output

def test_calculate_price(
    console_interface,
    monkeypatch,
    capsys,
):
    mock_input(
        monkeypatch,
        ["1", "1", "50", "500", ""],
    )

    console_interface.calculate_price()

    output = capsys.readouterr().out

    assert "Компания: Amazon" in output
    assert "Товар: ThinkPad" in output
    assert "Количество продаж: 50" in output
    assert "Затраты на продвижение: 500" in output
    assert "Прогнозируемая цена:" in output
    assert "Модель актуальна: Да" in output
    assert "Ошибка прогнозирования" not in output


@pytest.mark.parametrize(
    "answers",
    [
        ["0"],
        ["1", "0"],
        ["1", "1", "q"],
        ["1", "1", "50", "q"],
    ],
)
def test_calculate_price_cancel(
    console_interface,
    monkeypatch,
    capsys,
    answers,
):
    mock_input(monkeypatch, answers)

    console_interface.calculate_price()

    output = capsys.readouterr().out

    assert "Прогнозируемая цена:" not in output
    assert not console_interface.model_manager.predictor.is_trained

def test_show_price_statistics(
    console_interface,
    monkeypatch,
    capsys,
):
    mock_input(monkeypatch, ["1", "1", ""])

    console_interface.show_price_statistics()

    output = capsys.readouterr().out

    assert "Компания: Amazon" in output
    assert "Товар: ThinkPad" in output
    assert "Цены компании" in output
    assert "Цены конкурентов" in output
    assert "Общая статистика рынка" in output
    assert "Разница в процентах" in output


def test_show_competitors(
    console_interface,
    monkeypatch,
    capsys,
):
    mock_input(monkeypatch, ["1", "1", ""])

    console_interface.show_competitors()

    output = capsys.readouterr().out

    assert "Apple" in output
    assert "Intel" in output
    assert "Количество конкурентов: 2" in output


def test_show_companies(
    console_interface,
    monkeypatch,
    capsys,
):
    mock_input(monkeypatch, [""])

    console_interface.show_companies()

    output = capsys.readouterr().out

    assert "Amazon" in output
    assert "Apple" in output
    assert "Intel" in output
    assert "Всего: 3" in output


def test_show_products(
    console_interface,
    monkeypatch,
    capsys,
):
    mock_input(monkeypatch, [""])

    console_interface.show_products()

    output = capsys.readouterr().out

    assert "ThinkPad" in output
    assert "Всего: 1" in output

def test_show_price_statistics(
    console_interface,
    monkeypatch,
    capsys,
):
    mock_input(monkeypatch, ["1", "1", ""])

    console_interface.show_price_statistics()

    output = capsys.readouterr().out

    assert "Компания: Amazon" in output
    assert "Товар: ThinkPad" in output
    assert "Цены компании" in output
    assert "Цены конкурентов" in output
    assert "Общая статистика рынка" in output
    assert "Разница в процентах" in output


def test_show_competitors(
    console_interface,
    monkeypatch,
    capsys,
):
    mock_input(monkeypatch, ["1", "1", ""])

    console_interface.show_competitors()

    output = capsys.readouterr().out

    assert "Apple" in output
    assert "Intel" in output
    assert "Количество конкурентов: 2" in output


def test_show_companies(
    console_interface,
    monkeypatch,
    capsys,
):
    mock_input(monkeypatch, [""])

    console_interface.show_companies()

    output = capsys.readouterr().out

    assert "Amazon" in output
    assert "Apple" in output
    assert "Intel" in output
    assert "Всего: 3" in output


def test_show_products(
    console_interface,
    monkeypatch,
    capsys,
):
    mock_input(monkeypatch, [""])

    console_interface.show_products()

    output = capsys.readouterr().out

    assert "ThinkPad" in output
    assert "Всего: 1" in output
def test_show_database_info(
    console_interface,
    monkeypatch,
    capsys,
):
    mock_input(monkeypatch, [""])

    console_interface.show_database_info()

    output = capsys.readouterr().out

    assert "SQLite" in output
    assert "Количество записей: 60" in output
    assert "Количество компаний: 3" in output
    assert "Количество товаров: 1" in output
    assert "Импортировано файлов: 1" in output
    assert "model_data.csv" in output


def test_import_csv_cancel(
    console_interface,
    monkeypatch,
):
    mock_input(monkeypatch, ["0"])

    console_interface.import_csv()

    assert console_interface.repository.get_sales_count() == 60


def test_import_csv_missing_file(
    console_interface,
    monkeypatch,
    capsys,
    tmp_path,
):
    path = tmp_path / "missing.csv"

    mock_input(monkeypatch, [str(path), ""])

    console_interface.import_csv()

    output = capsys.readouterr().out

    assert "Файл не найден" in output


def test_import_csv_invalid_extension(
    console_interface,
    monkeypatch,
    capsys,
    tmp_path,
):
    path = tmp_path / "data.txt"
    path.write_text("test", encoding="utf-8")

    mock_input(monkeypatch, [str(path), ""])

    console_interface.import_csv()

    output = capsys.readouterr().out

    assert "Необходимо выбрать CSV-файл" in output


def test_import_csv_success(
    console_interface,
    monkeypatch,
    capsys,
    tmp_path,
):
    path = tmp_path / "new_data.csv"

    path.write_text(
        "price,count,add_cost,company,product\n"
        "1500,50,500,Amazon,ThinkPad\n",
        encoding="utf-8",
    )

    mock_input(monkeypatch, [str(path), ""])

    console_interface.import_csv()

    output = capsys.readouterr().out

    assert "Добавлено записей: 1" in output
    assert "Модель успешно обновлена" in output
    assert console_interface.repository.get_sales_count() == 61
    assert console_interface.model_manager.is_current()


def test_retrain_model(
    console_interface,
    monkeypatch,
    capsys,
):
    mock_input(monkeypatch, ["1", ""])

    console_interface.retrain_model()

    output = capsys.readouterr().out

    assert "Модель успешно обучена и сохранена" in output
    assert "MAE" in output
    assert "RMSE" in output
    assert "R2" in output
    assert console_interface.model_manager.is_current()


def test_retrain_model_cancel(
    console_interface,
    monkeypatch,
):
    mock_input(monkeypatch, ["0"])

    console_interface.retrain_model()

    assert not console_interface.model_manager.predictor.is_trained
def test_show_model_status_untrained(
    console_interface,
    monkeypatch,
    capsys,
):
    mock_input(monkeypatch, [""])

    console_interface.show_model_status()

    output = capsys.readouterr().out

    assert "Модель обучена: Нет" in output
    assert "Модель актуальна: Нет" in output


def test_show_model_status_trained(
    console_interface,
    monkeypatch,
    capsys,
):
    console_interface.model_manager.train()

    mock_input(monkeypatch, [""])

    console_interface.show_model_status()

    output = capsys.readouterr().out

    assert "Модель обучена: Да" in output
    assert "Модель актуальна: Да" in output
    assert "Файл модели существует: Да" in output
    assert "Модель готова к прогнозированию" in output


def test_show_model_metrics_untrained(
    console_interface,
    monkeypatch,
    capsys,
):
    mock_input(monkeypatch, [""])

    console_interface.show_model_metrics()

    output = capsys.readouterr().out

    assert "Модель ещё не обучена" in output


def test_show_model_metrics_trained(
    console_interface,
    monkeypatch,
    capsys,
):
    console_interface.model_manager.train()

    mock_input(monkeypatch, [""])

    console_interface.show_model_metrics()

    output = capsys.readouterr().out

    assert "Linear Regression" in output
    assert "Baseline" in output
    assert "MAE" in output
    assert "RMSE" in output
    assert "R2" in output


def test_print_empty_metrics(
    console_interface,
    capsys,
):
    console_interface.print_metrics({})

    output = capsys.readouterr().out

    assert "Метрики качества отсутствуют" in output
def test_get_import_history(repository):
    history = repository.get_import_history()

    assert len(history) == 1
    assert history.iloc[0]["rows_count"] == 3
    assert history.iloc[0]["file_name"]
    assert history.iloc[0]["imported_at"]


def test_get_import_history_empty(database):
    repository = DataRepository(database)

    history = repository.get_import_history()

    assert history.empty