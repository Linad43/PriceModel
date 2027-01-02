from time import perf_counter

from src.database import Database
from src.data_importer import DataImporter


def main() -> None:
    database = Database()
    database.initialize()

    print("База данных успешно инициализирована.")

    importer = DataImporter(database)

    start_time = perf_counter()

    imported_count = importer.import_data()

    elapsed_time = perf_counter() - start_time

    if imported_count == 0:
        print("Нет новых записей для импорта.")
    else:
        print(f"Импортировано записей: {imported_count}")

    print(f"Время импорта: {elapsed_time:.2f} сек.")


if __name__ == "__main__":
    main()
