from src.database.data_repository import DataRepository
from src.database.database import Database
from src.interfaces.console_interface import ConsoleInterface
from src.services.model_manager import ModelManager


def main() -> None:
    """Точка входа приложения."""

    database = Database()
    database.initialize()

    repository = DataRepository(database)
    model_manager = ModelManager(repository)
    model_manager.load()

    interface = ConsoleInterface(
        repository,
        model_manager,
    )

    try:
        interface.run()

    except (KeyboardInterrupt, EOFError):
        interface.clear_screen()
        print("Программа завершена.")


if __name__ == "__main__":
    main()
