#!/usr/bin/env bash
cd "$(dirname "$0")" || exit 1

fail() {
    echo "$1"
    read -r -p "Press Enter to exit..."
    exit 1
}

venv_python=.venv/bin/python
if ! "$venv_python" -c "" 2>/dev/null; then
    python3 -c "import sys; sys.exit(sys.version_info < (3, 10))" 2>/dev/null ||
        fail "Python 3.10+ was not found / Python 3.10+ не найден."
    echo "First launch: preparing the environment... / Первый запуск: готовлю окружение..."
    python3 -m venv --clear .venv ||
        fail "Cannot create the environment (on Debian/Ubuntu: sudo apt install python3-venv)."
fi

if ! cmp -s requirements.txt .venv/requirements.installed; then
    "$venv_python" -m pip install --disable-pip-version-check -r requirements.txt ||
        fail "Setup failed / Установка не удалась."
    cp requirements.txt .venv/requirements.installed
fi

"$venv_python" migrate.py
read -r -p "Press Enter to exit..."
