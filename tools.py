"""Системные функции «Верстака»: язык, Steam, обновления игры, чужие файлы, лог."""
import os
import re
import subprocess
import time
from pathlib import Path

EN = {
    "Главная": "Home", "Все моды": "All mods", "Оружие и эффекты": "Weapons & effects",
    "Оружие": "Weapons", "Звуки": "Sounds", "Эффекты": "Effects", "Трассеры": "Tracers",
    "Экран и прицел": "Screen & crosshair", "Прицел": "Crosshair", "Интерфейс": "Interface",
    "Мир и персонаж": "World & character", "Небо и мир": "Sky & world", "Зима": "Winter",
    "Одежда": "Clothing", "Тату": "Tattoos", "Транспорт": "Vehicles", "Оптимизация": "Optimization",
    "Установленные": "Installed", "Профиль": "Profile", "Настройки": "Settings",
    "Где установлена Rob Run?": "Where is Rob Run installed?",
    "Выберите папку с ROB RUN.exe. Это нужно один раз.": "Pick the folder with ROB RUN.exe. You only do this once.",
    "Выбрать папку": "Choose folder", "Найти через Steam": "Find via Steam",
    "Изменения можно откатить.": "Changes can be rolled back.",
    "↺  Вернуть всё": "↺  Restore all", "Вернуть всё": "Restore all",
    "Игра": "Game", "Моды": "Mods", "Изменения": "Changes", "Папка выбрана": "Folder selected",
    "Установлено: {}": "Installed: {}", "Есть, можно вернуть": "Yes, can be restored",
    "Оригинальные файлы": "Original files", "Папка модов": "Mods folder",
    "Модов в сохранённом наборе: {}": "Mods in the saved set: {}",
    "Сохранить текущий набор": "Save current set", "Применить профиль": "Apply profile",
    "Здесь пока пусто. Добавьте папку с модом.": "Nothing here yet. Add a mod folder.",
    "Открыть папку модов": "Open mods folder", "Обновить список": "Refresh list", "Ещё моды": "More mods",
    "Внимание": "Attention", "Не получилось": "Something went wrong",
    "Часть файлов изменилась или пропала. Проверьте целостность игры в её лаунчере.":
        "Some files changed or are missing. Verify the game files in its launcher.",
    "Не та папка": "Wrong folder", "Здесь нет ROB RUN.exe.":
        "There is no ROB RUN.exe here.",
    "Этот мод уже установлен.": "This mod is already installed.",
    "В папке мода нет файлов.": "The mod folder is empty.",
    "Файл {} уже занят другим модом.": "File {} is already used by another mod.",
    "Нет папки мода: {}": "Missing mod folder: {}",
    "Управление программой и файлами игры": "Manage the app and game files",
    "Аккаунт": "Account", "Имя": "Name", "Сохранить": "Save",
    "Хранится только на этом компьютере": "Stored on this computer only",
    "Программа": "App", "Язык": "Language", "Анимация": "Animation",
    "Папка игры": "Game folder", "После обновления игры": "After a game update",
    "Установить выбранные моды заново при запуске": "Reinstall your mods on the next start",
    "Вернуть как было": "Restore", "Моды применены. Откат вернёт оригинальные файлы.":
        "Mods are applied. Restoring brings back the original files.",
    "Моды не установлены.": "No mods installed.", "Вернуть оригинал": "Restore original",
    "Убрать чужие файлы": "Remove other files", "Копии": "Backups",
    "Файл для поддержки": "Support file",
    "Скопируйте verstak.log и вставьте в чат поддержки.": "Copy verstak.log and paste it into the support chat.",
    "Скопировать файл": "Copy file", "Показать в папке": "Show in folder",
    'ключ сохранён': 'key saved',
    'без ключа': 'no key',
    'Сборка {}': 'Build {}',
    'сборка {}': 'build {}',
    'ИГРАТЬ': 'PLAY',
    'Готова': 'Ready',
    'В игре: {}': 'In game: {}',
    'Нужно применить': 'Needs applying',
    'Всё применено': 'All applied',
    'Оригинал': 'Original',
    'выбор уже в игре': 'your selection is in the game',
    'откройте «Установленные»': 'open “Installed”',
    'файлы не менялись': 'files unchanged',
    'Изменён': 'Modified',
    'Как в игре': 'Game default',
    'тема интерфейса игры': 'game interface theme',
    'Профили': 'Profiles',
    'Сохранить текущий набор как профиль': 'Save current set as a profile',
    'Все': 'All',
    'Установлено': 'Installed',
    'Что сейчас в игре. Убирайте по одному — остальное останется': 'What is in the game now. Remove one at a time, the rest stays',
    'Другое': 'Other',
    'в игре': 'in game',
    'не установлено': 'not installed',
    'Настроить': 'Configure',
    'Убрать': 'Remove',
    'Нужно применить: игра обновилась или пропали файлы.': 'Needs applying: the game was updated or files are missing.',
    '✓ Всё выбранное уже в игре. Можно запускать Rob Run.': '✓ Everything selected is in the game. You can start Rob Run.',
    'Убрать всё': 'Remove all',
    'Применить': 'Apply',
    'Ключ «Верстака»': 'Verstak key',
    'Аккаунт: {}': 'Account: {}',
    'Ключ сохранён. Сервер проверки не подключён.': 'Key saved. No verification server is connected.',
    'Ключ не введён.': 'No key entered.',
    'Неверный формат ключа.': 'Invalid key format.',
    'Ссылка пока не задана.': 'No link set yet.',
    'Ключ удалён.': 'Key removed.',
    'Активировать': 'Activate',
    'Купить ключ': 'Buy a key',
    'Проверить ещё раз': 'Check again',
    'Бесплатная версия (Telegram)': 'Free version (Telegram)',
    'Профиль на сайте': 'Profile on the website',
    'Удалить ключ': 'Remove key',
    'Вернуть игру в оригинал': 'Restore the original game',
    'Изменить ключ': 'Change key',
    'Ключ: {} · модов установлено: {}': 'Key: {} · mods installed: {}',
    'не введён': 'not entered',
    'Анимация гифки': 'GIF animation',
    "Игрок": "Player", "Изменить имя": "Change name", "Выбрать папку…": "Choose folder…",
    "Локальный профиль · установлено модов: {}": "Local profile · mods installed: {}",
    "Автоматически установить выбранные моды заново": "Reinstall your selected mods automatically",
    "Не выбрана": "Not selected",
    "Игра не найдена в библиотеках Steam.": "The game was not found in your Steam libraries.",
    "Убрать эти файлы? Они будут перенесены в _verstak\\removed:\n\n{}":
        "Remove these files? They will be moved to _verstak\\removed:\n\n{}",
    "Не удалось восстановить: {}": "Could not restore: {}",
    "Только меню: в игре ничего не меняется.": "Menu only: nothing changes in the game.",
    "Есть старые моды": "Old mods found",
    "уберите их в «Установленные»": "remove them in “Installed”",
    "Остались моды от прошлой версии.": "Mods from an earlier version remain.",
    "Игра не изменена.": "The game is unchanged.",
    "ЛУПА": "ZOOM",
    "Только выбранные": "Selected only",
    "Профиль {}": "Profile {}",
    "Профиль с тем же названием будет перезаписан.": "A profile with the same name is overwritten.",
    "Введите название, например «Зима», и сохраните набор.": "Enter a name, such as “Winter”, and save the set.",
    "Модов: {}": "Mods: {}",
    "Удалить": "Delete",
    "Профилей может быть не больше {}.": "You can have up to {} profiles.",
    "Удалить профиль «{}»?": "Delete the profile “{}”?",
    "Применить: {}": "Apply: {}",
    "Вышла сборка {} · Скачать": "Build {} is out · Download",
    "Обновление": "Update",
    "Скачайте VerstakSetup.exe. Перед установкой эта программа закроется.":
        "Download VerstakSetup.exe. This app will close before you install it.",
    "Лог скопирован. Вставьте его в чат (Ctrl+V) и отправьте.":
        "The log is copied. Paste it into the chat (Ctrl+V) and send.",
    "Отправить в поддержку": "Send to support",
    "Поиск по названию (Ctrl+F)": "Search by name (Ctrl+F)",
    "Горячие клавиши: Ctrl+F — поиск, Esc — на главную": "Shortcuts: Ctrl+F to search, Esc for Home",
    "Ничего не найдено.": "Nothing found.",
    "Крест + точка": "Cross + dot",
    "Крест с зазором": "Gap cross",
    "Круг + точка": "Circle + dot",
    "Круг + крест": "Circle + cross",
    "Кольцо с разрывами": "Broken ring",
    "Треугольник": "Triangle",
    "Шеврон": "Chevron",
    "Звезда": "Star",
    "Скобки": "Brackets",
    "Четыре точки": "Four dots",
    "Жирный плюс": "Bold plus",
    "Планета": "Planet",
    "Снайпер": "Sniper",
    "Обводка": "Outline",
    "Только предпросмотр: в игре ничего не меняется.": "Preview only: nothing changes in the game.",
    "ЛУПА ×4": "ZOOM ×4",
    "Крест": "Cross",
    "Т-образный": "T-shape",
    "Косой крест": "X cross",
    "Точка": "Dot",
    "Круг": "Circle",
    "Квадрат": "Square",
    "Ромб": "Diamond",
    "Размер": "Size",
    "Толщина": "Thickness",
    "Зазор": "Gap",
    "Точка в центре": "Center dot",
}
language = "ru"


def set_language(choice):
    """choice: auto (как в Windows), ru или en."""
    global language
    if choice == "auto":
        try:
            import ctypes
            code = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            choice = "ru" if code & 0x3ff == 0x19 else "en"
        except (AttributeError, OSError):
            choice = "ru"
    language = choice


def tr(value, *args):
    if language == "en":
        value = EN.get(value, value)
    return value.format(*args) if args else value


def game_exe(game):
    exe = Path(game) / "ROB RUN.exe"
    return exe if exe.is_file() else None


def steam_build(game):
    """Номер сборки игры из файла Steam appmanifest_*.acf."""
    folder = Path(game)
    for manifest in folder.parent.parent.glob("appmanifest_*.acf"):
        text = manifest.read_text("utf-8", errors="replace")
        installed = re.search(r'"installdir"\s+"([^"]+)"', text)
        build = re.search(r'"buildid"\s+"(\d+)"', text)
        if installed and build and installed.group(1).lower() == folder.name.lower():
            return build.group(1)
    return None


def signature(game):
    """Меняется, когда игру обновляют."""
    if not game_exe(game):
        return ""
    build = steam_build(game)
    if build:
        return f"steam:{build}"
    stats = [p.stat() for p in (game_exe(game), Path(game) / "GameAssembly.dll") if p.exists()]
    return ";".join(f"{i.st_size}:{i.st_mtime_ns}" for i in stats)


def game_build(game):
    return (game and game_exe(game) and steam_build(game)) or "—"


def find_steam_game(steam=None):
    if steam is None:
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
                steam = winreg.QueryValueEx(key, "SteamPath")[0]
        except (ImportError, OSError):
            return None
    libraries = [Path(steam)]
    vdf = Path(steam) / "steamapps" / "libraryfolders.vdf"
    if vdf.exists():
        text = vdf.read_text("utf-8", errors="replace")
        libraries += [Path(p.replace("\\\\", "\\")) for p in re.findall(r'"path"\s+"([^"]+)"', text)]
    for library in libraries:
        for name in ("Rob Run",):
            folder = library / "steamapps" / "common" / name
            if game_exe(folder):
                return str(folder)
    return None


def foreign_files(game, state):
    """Известные файлы сторонних модов, которые ставил не «Верстак»."""
    game = Path(game)
    ours = {rel.lower() for files in state.values() for rel in files}
    found = []
    for pattern in ("*.asi", "ScriptHookV*.dll", "dinput8.dll", "dsound.dll"):
        found += game.glob(pattern)
    for folder in ("mods", "scripts"):
        found += (game / folder).rglob("*")
    return sorted({p for p in found
                   if p.is_file() and p.relative_to(game).as_posix().lower() not in ours})


def move_away(game, files):
    """Не удаляет, а переносит в _verstak/removed."""
    game = Path(game)
    target = game / "_verstak" / "removed" / time.strftime("%Y%m%d-%H%M%S")
    for path in files:
        dst = target / path.relative_to(game)
        dst.parent.mkdir(parents=True, exist_ok=True)
        os.replace(path, dst)


def log(path, message):
    try:
        with open(path, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {message}\n")
    except OSError:
        pass


def copy_file_to_clipboard(path):
    quoted = "'" + str(path).replace("'", "''") + "'"
    powershell = (Path(os.environ.get("SystemRoot", r"C:\Windows"))
                  / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe")
    subprocess.run([str(powershell), "-NoProfile", "-Command", f"Set-Clipboard -LiteralPath {quoted}"],
                   check=True, creationflags=subprocess.CREATE_NO_WINDOW)


def show_in_folder(path):
    subprocess.Popen(f'explorer /select,"{path}"')
