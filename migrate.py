"""Entry point: python migrate.py"""

import sys

if sys.version_info < (3, 10):
    sys.exit("Migratify needs Python 3.10 or newer / Нужен Python 3.10 или новее.")

try:
    from migratify.cli import main
except ModuleNotFoundError as error:
    sys.exit(
        f"Missing package / Не установлен пакет: {error.name}\n"
        "Run start.bat (Windows) or ./start.sh, or: python -m pip install -r requirements.txt"
    )

if __name__ == "__main__":
    main()
