"""Interface texts in English and Russian."""

TEXTS = {
    "en": {
        "main_menu": ("\n=== MAIN MENU ===\n"
                      "1. Migrate one CSV (to Liked Songs or a playlist)\n"
                      "2. Migrate a folder of CSVs (each becomes a playlist)\n"
                      "3. Review tracks that were not matched\n"
                      "4. Sign in to YouTube Music again\n"
                      "5. Reset progress\n"
                      "0. Exit"),
        "bad_choice": "There is no such option.",
        "auth_help": ("\nSign in to YouTube Music:\n"
                      "  1. Open music.youtube.com and make sure you are logged in.\n"
                      "  2. Press F12, open the Network tab, type 'browse' in the filter, reload the page.\n"
                      "  3. Right-click a 'browse' request -> Copy -> Copy as cURL (bash).\n"
                      "Then press Enter here: the text is taken from the clipboard.\n"
                      "(You can also paste it here, or type 0 to cancel.)"),
        "auth_checking": "Checking the session...",
        "auth_ok": "Signed in as {name}.",
        "auth_rejected": "YouTube Music did not accept this session. Copy a fresh request and try again.",
        "auth_saved_expired": "The saved session has expired.",
        "auth_offline": "Cannot reach YouTube Music. Check your connection (or VPN) and try again.",
        "auth_file_note": "headers.txt holds your session cookies; you can delete it now.",
        "auth_empty": "The clipboard is empty.",
        "auth_url": "That is a link, not a cURL command. Use Copy -> Copy as cURL (bash).",
        "auth_powershell": "That is the PowerShell variant. Choose Copy as cURL (bash).",
        "auth_fetch": "That is the fetch variant, it has no cookies. Choose Copy as cURL (bash).",
        "auth_no_headers": "No request headers found in the text. Use Copy as cURL (bash).",
        "auth_no_cookie": "There are no cookies in this request. Copy a 'browse' request.",
        "auth_not_logged_in": "The cookies are not from a signed-in account. Log in to YouTube Music first.",
        "csv_pick": "\nWhich file?",
        "csv_path": "Number, or drag a CSV file into this window (0 to cancel): ",
        "csv_missing": "File not found: {path}",
        "csv_empty": "The file is empty.",
        "csv_no_columns": "Cannot find a track title column. Columns in the file: {detail}",
        "csv_no_tracks": "There are no tracks in the file.",
        "csv_loaded": "{count} tracks in {name}.",
        "csv_howto": "Export your Spotify library at https://exportify.net/ and put the file next to the program.",
        "mode_menu": ("\n=== MODE ===\n"
                      "1. All tracks\n"
                      "2. A range of rows\n"
                      "3. Dry run: only search, change nothing"),
        "range_prompt": "Range, for example 100-500: ",
        "range_bad": "Invalid range.",
        "order_menu": ("\n=== ORDER ===\n"
                       "1. Same as in the file (recommended)\n"
                       "2. Reversed"),
        "smart_menu": ("\n=== MATCHING ===\n"
                       "1. Careful: compare title, artist and length; doubtful ones go to review (recommended)\n"
                       "2. Take the first search result"),
        "dest_menu": ("\n=== DESTINATION ===\n"
                      "1. Liked Songs\n"
                      "2. New playlist\n"
                      "3. Existing playlist"),
        "playlist_title": "Playlist title [{default}]: ",
        "playlist_reuse": "You already created '{name}' with Migratify. Continue filling it? (y/n): ",
        "playlist_created": "Playlist created: {name}",
        "playlist_none": "You have no playlists yet.",
        "playlist_number": "Playlist number, 0 to cancel: ",
        "liked_name": "Liked Songs",
        "starting": "\nStarting. Press Ctrl+C to stop; progress is kept.",
        "dry_run": "Dry run: nothing in your account will change.",
        "dry_report": "Report: {path}",
        "summary": ("\nDone {processed}/{total}: added {added}, already there {skipped}, "
                    "for review {review}, errors {errors}."),
        "summary_dry": "\nChecked {processed}/{total}: found {found}, doubtful {review}, errors {errors}.",
        "failed_saved": "{count} tracks to review: {path} (menu item 3).",
        "stopped_user": "Stopped. Run again to continue where you left off.",
        "stopped_session": "The session expired. Choose menu item 4, then run the migration again.",
        "stopped_blocked": "YouTube Music is limiting your account. Wait a few hours, then run again.",
        "stopped_offline": "Lost the connection to YouTube Music. Run again to continue.",
        "stopped_errors": "Too many errors in a row, stopped. Last error: {detail}",
        "batch_wait": "Put your CSV files into {path} and press Enter (0 to cancel): ",
        "batch_empty": "There are no CSV files in the folder.",
        "batch_file": "\n--- {name}: {count} tracks ---",
        "review_none": "Nothing to review.",
        "review_header": "\n[{n}/{total}] {track}  ({duration})  ->  {destination}",
        "review_nothing": "  Nothing found.",
        "review_prompt": "Number to add, Enter to keep for later, d to drop, q to quit: ",
        "review_added": "  Added.",
        "reset_confirm": "Forget what was already migrated and the review list? (y/n): ",
        "reset_done": "Progress reset.",
        "state_damaged": "The progress file was damaged and has been moved to {path}.",
        "error": "Error: {detail}",
        "bye": "Bye.",
    },
    "ru": {
        "main_menu": ("\n=== ГЛАВНОЕ МЕНЮ ===\n"
                      "1. Перенести один CSV (в «Понравившиеся» или плейлист)\n"
                      "2. Перенести папку с CSV (каждый файл станет плейлистом)\n"
                      "3. Разобрать ненайденные треки\n"
                      "4. Войти в YouTube Music заново\n"
                      "5. Сбросить прогресс\n"
                      "0. Выход"),
        "bad_choice": "Такого пункта нет.",
        "auth_help": ("\nВход в YouTube Music:\n"
                      "  1. Откройте music.youtube.com и убедитесь, что вошли в аккаунт.\n"
                      "  2. Нажмите F12, вкладка Network (Сеть), в фильтре введите 'browse', обновите страницу.\n"
                      "  3. Правой кнопкой по запросу 'browse' -> Copy -> Copy as cURL (bash).\n"
                      "Затем нажмите здесь Enter: текст возьмётся из буфера обмена.\n"
                      "(Можно и вставить его сюда, или ввести 0 для отмены.)"),
        "auth_checking": "Проверяю сессию...",
        "auth_ok": "Вы вошли как {name}.",
        "auth_rejected": "YouTube Music не принял эту сессию. Скопируйте свежий запрос и попробуйте ещё раз.",
        "auth_saved_expired": "Сохранённая сессия истекла.",
        "auth_offline": "Нет связи с YouTube Music. Проверьте интернет (или VPN) и попробуйте ещё раз.",
        "auth_file_note": "В headers.txt лежат cookie вашей сессии, теперь его можно удалить.",
        "auth_empty": "Буфер обмена пуст.",
        "auth_url": "Это ссылка, а не команда cURL. Нужно Copy -> Copy as cURL (bash).",
        "auth_powershell": "Это вариант для PowerShell. Выберите Copy as cURL (bash).",
        "auth_fetch": "Это вариант fetch, в нём нет cookie. Выберите Copy as cURL (bash).",
        "auth_no_headers": "В тексте нет заголовков запроса. Нужно Copy as cURL (bash).",
        "auth_no_cookie": "В этом запросе нет cookie. Скопируйте запрос 'browse'.",
        "auth_not_logged_in": "Cookie не от вошедшего аккаунта. Сначала войдите в YouTube Music.",
        "csv_pick": "\nКакой файл переносить?",
        "csv_path": "Номер из списка или перетащите CSV-файл в это окно (0 — отмена): ",
        "csv_missing": "Файл не найден: {path}",
        "csv_empty": "Файл пустой.",
        "csv_no_columns": "Не нахожу колонку с названием трека. Колонки в файле: {detail}",
        "csv_no_tracks": "В файле нет треков.",
        "csv_loaded": "Треков в {name}: {count}.",
        "csv_howto": "Выгрузите библиотеку Spotify на https://exportify.net/ и положите файл рядом с программой.",
        "mode_menu": ("\n=== РЕЖИМ ===\n"
                      "1. Все треки\n"
                      "2. Диапазон строк\n"
                      "3. Тестовый: только поиск, ничего не меняется"),
        "range_prompt": "Диапазон, например 100-500: ",
        "range_bad": "Неверный диапазон.",
        "order_menu": ("\n=== ПОРЯДОК ===\n"
                       "1. Как в файле (рекомендуется)\n"
                       "2. Наоборот"),
        "smart_menu": ("\n=== ПОДБОР ===\n"
                       "1. Аккуратный: сверять название, артиста и длину; сомнительные — на проверку (рекомендуется)\n"
                       "2. Брать первый результат поиска"),
        "dest_menu": ("\n=== КУДА ===\n"
                      "1. В «Понравившиеся»\n"
                      "2. В новый плейлист\n"
                      "3. В существующий плейлист"),
        "playlist_title": "Название плейлиста [{default}]: ",
        "playlist_reuse": "Плейлист «{name}» уже создавался через Migratify. Продолжить его заполнять? (y/n): ",
        "playlist_created": "Плейлист создан: {name}",
        "playlist_none": "У вас пока нет плейлистов.",
        "playlist_number": "Номер плейлиста, 0 для отмены: ",
        "liked_name": "Понравившиеся",
        "starting": "\nНачинаю. Ctrl+C — остановить, прогресс сохранится.",
        "dry_run": "Тестовый режим: в аккаунте ничего не изменится.",
        "dry_report": "Отчёт: {path}",
        "summary": ("\nГотово {processed}/{total}: добавлено {added}, уже были {skipped}, "
                    "на проверку {review}, ошибок {errors}."),
        "summary_dry": "\nПроверено {processed}/{total}: найдено {found}, сомнительных {review}, ошибок {errors}.",
        "failed_saved": "Треков на проверку: {count}. Список: {path} (пункт меню 3).",
        "stopped_user": "Остановлено. Запустите снова, чтобы продолжить с того же места.",
        "stopped_session": "Сессия истекла. Выберите пункт меню 4 и запустите перенос ещё раз.",
        "stopped_blocked": "YouTube Music ограничил ваш аккаунт. Подождите несколько часов и запустите снова.",
        "stopped_offline": "Пропала связь с YouTube Music. Запустите снова, чтобы продолжить.",
        "stopped_errors": "Слишком много ошибок подряд, остановился. Последняя: {detail}",
        "batch_wait": "Положите CSV-файлы в папку {path} и нажмите Enter (0 — отмена): ",
        "batch_empty": "В папке нет CSV-файлов.",
        "batch_file": "\n--- {name}: треков {count} ---",
        "review_none": "Разбирать нечего.",
        "review_header": "\n[{n}/{total}] {track}  ({duration})  ->  {destination}",
        "review_nothing": "  Ничего не найдено.",
        "review_prompt": "Номер — добавить, Enter — оставить на потом, d — убрать из списка, q — выйти: ",
        "review_added": "  Добавлено.",
        "reset_confirm": "Забыть, что уже перенесено, и список на проверку? (y/n): ",
        "reset_done": "Прогресс сброшен.",
        "state_damaged": "Файл прогресса был повреждён и переименован в {path}.",
        "error": "Ошибка: {detail}",
        "bye": "Пока.",
    },
}
