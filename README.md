# Migratify

Переносит музыкальную библиотеку из CSV (Spotify и другие сервисы) в YouTube Music.

[English version](#english-version)

## Возможности

- Консольное меню на русском и английском.
- Читает CSV из Exportify, TuneMyMusic и Soundiiz.
- Сверяет название, артиста и длительность. Сомнительные совпадения не добавляет, а откладывает: вариант можно выбрать вручную.
- Переносит в «Понравившиеся», в новый или существующий плейлист, или целой папкой CSV.
- Помнит уже перенесённые треки: можно остановиться и продолжить, повторный запуск не создаёт дублей.
- Пробный прогон: только поиск, с отчётом `data/dry_run.csv`.

Место назначения только одно: YouTube Music.

## Запуск

1. Нужен Python 3.10+. В Windows: `winget install Python.Python.3.13`.
2. Windows: двойной клик по `start.bat`. Linux и macOS: `bash start.sh`.

При первом запуске создаётся окружение `.venv` и ставятся зависимости.

Программа работает в консоли: выберите язык, дальше идите по пунктам меню. `Ctrl+C` останавливает перенос, прогресс сохраняется.

## 1. Получите CSV

- **Spotify:** [Exportify](https://exportify.net/), войдите и экспортируйте `Liked Songs` или плейлист.
- **Apple Music, SoundCloud и другие:** [TuneMyMusic](https://www.tunemymusic.com/ru/) или [Soundiiz](https://soundiiz.com/), экспорт в CSV.

Положите файл рядом с программой, и он появится в списке. Или перетащите его в окно консоли, когда программа спросит путь.

## 2. Войдите в YouTube Music

1. Откройте [music.youtube.com](https://music.youtube.com/) и войдите в аккаунт.
2. Нажмите `F12`, откройте вкладку Network (Сеть).
3. Введите `browse` в фильтре и обновите страницу.
4. Правой кнопкой по запросу `browse` → `Copy` → `Copy as cURL (bash)`.
5. Когда Migratify попросит войти, нажмите Enter: текст возьмётся из буфера обмена.

Сессия сохраняется в `data/browser.json`. Это ключ к вашему аккаунту: никому его не отправляйте.

## 3. Перенесите

Пункт меню 1 переносит один CSV: программа спросит, какой файл, какие строки и куда. Для первого раза выберите тестовый режим: в аккаунте ничего не изменится.

Чтобы перенести сразу несколько плейлистов, положите CSV в папку `csv_batch` и выберите пункт 2.

## Если что-то пошло не так

- **Сессия истекла:** пункт меню 4, вставьте свежий cURL и запустите перенос ещё раз. Прогресс не теряется.
- **YouTube ограничил аккаунт:** подождите несколько часов и продолжите.
- **Не все треки нашлись:** пункт меню 3. Тот же список лежит в `failed_songs.csv`. Список от версии 1.x не удаляется, а переименовывается в `failed_songs_old1.csv`.

## Для разработки

```
python -m pip install -r requirements.txt
python -m unittest discover -s tests
python migrate.py
```

- `migratify/engine.py`: перенос. Не печатает и не спрашивает.
- `migratify/cli.py`: консоль.

## Благодарности

- [ytmusicapi](https://github.com/sigma67/ytmusicapi), библиотека для работы с YouTube Music.
- Marseille и c1mcp2 помогли найти и исправить проблему с разбором cURL.

---

# English version

Moves a music library from a CSV export (Spotify and others) into YouTube Music.

## Features

- A console menu in Russian and English.
- Reads CSV files from Exportify, TuneMyMusic and Soundiiz.
- Compares title, artist and length. Doubtful matches are not added: you can pick the right one by hand.
- Migrates into Liked Songs, a new or existing playlist, or a whole folder of CSVs.
- Remembers migrated tracks: you can stop and continue, and running again makes no duplicates.
- Dry run: search only, with a report in `data/dry_run.csv`.

YouTube Music is the only destination.

## Running

1. Python 3.10+ is required. On Windows: `winget install Python.Python.3.13`.
2. Windows: double-click `start.bat`. Linux and macOS: `bash start.sh`.

The first launch creates a `.venv` environment and installs the dependencies.

The program runs in the console: pick a language, then follow the menu. `Ctrl+C` stops a migration and keeps the
progress.

## 1. Get a CSV

- **Spotify:** [Exportify](https://exportify.net/), log in and export `Liked Songs` or a playlist.
- **Apple Music, SoundCloud and others:** [TuneMyMusic](https://www.tunemymusic.com/) or
  [Soundiiz](https://soundiiz.com/), export to CSV.

Put the file next to the program and it shows up in the list, or drag it into the console when asked for a path.

## 2. Sign in to YouTube Music

1. Open [music.youtube.com](https://music.youtube.com/) and log in.
2. Press `F12` and open the Network tab.
3. Type `browse` in the filter and reload the page.
4. Right-click a `browse` request → `Copy` → `Copy as cURL (bash)`.
5. When Migratify asks you to sign in, press Enter: the text is taken from the clipboard.

The session is saved in `data/browser.json`. It gives access to your account: never share it.

## 3. Migrate

Menu item 1 migrates one CSV: it asks which file, which rows and where to. Pick the dry run the first time: nothing
in the account changes.

To move several playlists at once, put CSV files into `csv_batch` and pick item 2.

## Troubleshooting

- **Session expired:** menu item 4, paste a fresh cURL and start the migration again. Progress is kept.
- **YouTube is limiting the account:** wait a few hours and continue.
- **Some tracks were not matched:** menu item 3. The same list is in `failed_songs.csv`. A list left by 1.x is not
  deleted but renamed to `failed_songs_old1.csv`.
