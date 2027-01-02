from unittest.mock import Mock

import pytest

from src.main import main


@pytest.fixture
def main_dependencies(monkeypatch):
    """Подменяет зависимости точки входа приложения."""

    database = Mock()
    repository = Mock()
    model_manager = Mock()
    interface = Mock()

    monkeypatch.setattr(
        "src.main.Database",
        Mock(return_value=database),
    )

    monkeypatch.setattr(
        "src.main.DataRepository",
        Mock(return_value=repository),
    )

    monkeypatch.setattr(
        "src.main.ModelManager",
        Mock(return_value=model_manager),
    )

    monkeypatch.setattr(
        "src.main.ConsoleInterface",
        Mock(return_value=interface),
    )

    return database, repository, model_manager, interface


def test_main(main_dependencies):
    """Проверяет запуск приложения."""

    database, _, model_manager, interface = main_dependencies

    main()

    database.initialize.assert_called_once()
    model_manager.load.assert_called_once()
    interface.run.assert_called_once()


@pytest.mark.parametrize(
    "error",
    [
        KeyboardInterrupt,
        EOFError,
    ],
)
def test_main_interrupted(
    main_dependencies,
    capsys,
    error,
):
    """Проверяет корректное завершение приложения."""

    _, _, _, interface = main_dependencies

    interface.run.side_effect = error

    main()

    output = capsys.readouterr().out

    interface.clear_screen.assert_called_once()

    assert "Программа завершена." in output
