"""Верстак: установщик и меню в одном файле. Моды в игру не ставит.

Файл VerstakSetup.exe устанавливает программу, его копия Verstak.exe открывает меню.
"""
import functools
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import tkinter as tk
import urllib.request
from pathlib import Path
from tkinter import filedialog, messagebox



# ===== Переводы и системные функции =====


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


# ===== Общие элементы и установщик =====


BG, INK, MUTE, ACC = "#0b0b0c", "#ececee", "#8e8e93", "#2c2c31"
FIELD, LIGHT = "#1b1b1e", "#d1b47a"
def fetch(source, target, progress):
    """Скачивает (ссылка) или копирует (путь) файл по частям; progress(получено, всего)."""
    part = target.with_name(target.name + ".part")
    try:
        if isinstance(source, Path):
            stream, total = open(source, "rb"), source.stat().st_size
        else:
            stream = urllib.request.urlopen(source, timeout=30)
            total = int(stream.headers.get("Content-Length") or 0)
        done = 0
        with stream, open(part, "wb") as out:
            while chunk := stream.read(1 << 16):
                out.write(chunk)
                done += len(chunk)
                progress(done, total)
        with open(part, "rb") as f:
            head = f.read(2)
        if (total and done != total) or head != b"MZ":
            raise OSError("Файл скачался не полностью или это не программа. Попробуйте ещё раз.")
        os.replace(part, target)
    finally:
        part.unlink(missing_ok=True)


def q(text):
    return "'" + str(text).replace("'", "''") + "'"


def shortcuts(exe):
    script = "$ErrorActionPreference='Stop';$w=New-Object -ComObject WScript.Shell;"
    for place in ("Desktop", "Programs"):
        script += (f"$s=$w.CreateShortcut((Join-Path ([Environment]::GetFolderPath('{place}')) 'Verstak.lnk'));"
                   f"$s.TargetPath={q(exe)};$s.WorkingDirectory={q(exe.parent)};$s.Save();")
    powershell = (Path(os.environ.get("SystemRoot", r"C:\Windows"))
                  / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe")
    subprocess.run([str(powershell), "-NoProfile", "-Command", script], check=True,
                   creationflags=subprocess.CREATE_NO_WINDOW)


def mix(a, b, t):
    return "#" + "".join(f"{round(int(a[i:i+2], 16) * (1 - t) + int(b[i:i+2], 16) * t):02x}" for i in (1, 3, 5))


@functools.lru_cache(maxsize=None)
def pill(w, h, color, knob=None, radius=None, bg=BG, edge=None, knob_color="#ffffff"):
    """Картинка капсулы со сглаженными краями; knob задаёт центр кружка по x.

    Готовые картинки запоминаются, а прямая середина считается один раз на строку:
    иначе большие блоки рисуются так долго, что окно зависает.
    """
    img, r, rows = tk.PhotoImage(width=w, height=h), radius or h / 2, []

    def pixel(x, y):
        px, py = x + .5, y + .5
        d = ((px - min(max(px, r), w - r)) ** 2 + (py - min(max(py, r), h - r)) ** 2) ** .5
        c = mix(bg, edge or color, min(max(r - d + .5, 0), 1))
        if edge:
            c = mix(c, color, min(max(r - d - .5, 0), 1))
        if knob is not None:
            k = ((px - knob) ** 2 + (py - r) ** 2) ** .5
            c = mix(c, knob_color, min(max(r - 4 - k + .5, 0), 1))
        return c

    clear = bg is None  # углы прозрачные: кнопка лежит поверх картинки
    if clear:
        bg = "#141416"
    side = int(r) + 2
    for y in range(h):
        if knob is None and w > 2 * side:
            row = ([pixel(x, y) for x in range(side)] + [pixel(side, y)] * (w - 2 * side)
                   + [pixel(x, y) for x in range(w - side, w)])
        else:
            row = [pixel(x, y) for x in range(w)]
        rows.append("{" + " ".join(row) + "}")
    img.put(" ".join(rows))
    if clear:
        for y in range(h):
            for x in (x for x in range(w) if x < r or x >= w - r):
                px, py = x + .5, y + .5
                if ((px - min(max(px, r), w - r)) ** 2 + (py - min(max(py, r), h - r)) ** 2) ** .5 > r:
                    img.transparency_set(x, y, True)
    return img


def rounded(parent, text, w, h, color, ink, command):
    img = pill(w, h, color)
    b = tk.Button(parent, text=text, image=img, compound="center", fg=ink, activeforeground=ink,
                  bg=BG, activebackground=BG, bd=0, relief="flat", cursor="hand2", highlightthickness=0,
                  font=("Segoe UI", 11, "bold"), command=command)
    b.image = img
    return b


class Setup(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Установка «Верстака»")
        self.configure(bg=BG, padx=36, pady=28)
        self.resizable(False, False)
        self.after(10, self.round_window)
        self.path = tk.StringVar(value=str(Path(os.environ["LOCALAPPDATA"]) / "Programs" / "Verstak"))
        self.link, self.start = tk.BooleanVar(value=True), tk.BooleanVar(value=True)
        head = tk.Frame(self, width=600, height=34, bg=BG)
        head.pack_propagate(False)
        head.pack()
        close = rounded(head, "✕", 34, 34, FIELD, INK, self.destroy)
        close.pack(side="right")
        head.bind("<ButtonPress-1>", self.grab_window)
        head.bind("<B1-Motion>", self.drag_window)
        self.label("Верстак", 22, LIGHT, "bold")
        self.label("Меню оформления, игру не меняет · версия 2.0", 10, MUTE)
        self.label("Папка установки", 11, INK, "bold")
        row = tk.Frame(self, bg=BG)
        row.pack(fill="x", pady=4)
        field = tk.Canvas(row, width=496, height=34, bg=BG, highlightthickness=0)
        field.image = pill(496, 34, FIELD, radius=12)
        field.create_image(0, 0, image=field.image, anchor="nw")
        entry = tk.Entry(field, textvariable=self.path, relief="flat", bd=0, highlightthickness=0,
                         bg=FIELD, fg=INK, insertbackground=INK, font=("Segoe UI", 10))
        field.create_window(14, 17, window=entry, anchor="w", width=468)
        field.pack(side="left")
        change = rounded(row, "Изменить", 92, 30, ACC, "#ffffff", self.choose)
        lit = pill(92, 30, "#3d3d44")
        change.bind("<Enter>", lambda e, b=change, i=lit: b.config(image=i))
        change.bind("<Leave>", lambda e, b=change: b.config(image=b.image))
        change.config(font=("Segoe UI", 9, "bold"))
        change.pack(side="left", padx=(8, 0))
        self.toggle("Ярлык на рабочем столе", "И в меню «Пуск»", self.link)
        self.toggle("Запустить после установки", "", self.start)
        self.bar = tk.Canvas(self, width=600, height=42, bg=BG, highlightthickness=0)
        self.bar.image = pill(600, 42, FIELD, radius=14)
        self.bar.create_image(0, 0, image=self.bar.image, anchor="nw")
        self.bar.create_text(18, 18, text="Готов к установке", anchor="w", fill=INK,
                             font=("Segoe UI", 10, "bold"), tags="status")
        self.bar.create_text(582, 18, text="0%", anchor="e", fill=INK,
                             font=("Segoe UI", 10, "bold"), tags="percent")
        self.bar.pack(pady=12)
        self.button = rounded(self, "Установить", 260, 40, ACC, "#ffffff", self.install)
        self.button.pack(pady=(2, 0))
        hover = pill(260, 40, "#3d3d44")
        self.button.bind("<Enter>", lambda e: self.button.config(image=hover))
        self.button.bind("<Leave>", lambda e: self.button.config(image=self.button.image))

    def toggle(self, title, note, var):
        row = tk.Frame(self, bg=BG)
        row.pack(fill="x", pady=6)
        texts = tk.Frame(row, bg=BG)
        texts.pack(side="left")
        tk.Label(texts, text=title, bg=BG, fg=INK, font=("Segoe UI", 11, "bold")).pack(anchor="w")
        if note:
            tk.Label(texts, text=note, bg=BG, fg=MUTE, font=("Segoe UI", 9)).pack(anchor="w")
        frames = []
        for i in range(13):
            t = i / 12
            t = t * t * (3 - 2 * t)  # мягкий разгон и торможение
            frames.append(pill(52, 28, mix("#2a2a2f", LIGHT, t), 14 + 24 * t))
        pos = 12 if var.get() else 0
        switch = tk.Button(row, image=frames[pos], bg=BG, activebackground=BG,
                           bd=0, relief="flat", cursor="hand2")
        switch.frames = frames
        job = None

        def slide():
            nonlocal pos, job
            goal = 12 if var.get() else 0
            job = None
            if pos != goal:
                pos += 1 if goal > pos else -1
                switch.config(image=frames[pos])
                job = self.after(15, slide)

        def flip():
            var.set(not var.get())
            if job is None:
                slide()

        switch.config(command=flip)
        switch.pack(side="right")

    def round_window(self):
        """Убирает системную рамку и скругляет углы окна."""
        import ctypes
        from ctypes import wintypes
        user32, gdi32 = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
        user32.GetParent.restype = wintypes.HWND
        user32.GetParent.argtypes = [wintypes.HWND]
        user32.SetWindowRgn.argtypes = [wintypes.HWND, wintypes.HRGN, wintypes.BOOL]
        gdi32.CreateRoundRectRgn.restype = wintypes.HRGN

        self.overrideredirect(True)
        self.update_idletasks()
        w, h = self.winfo_reqwidth(), self.winfo_reqheight()
        x, y = (self.winfo_screenwidth() - w) // 2, (self.winfo_screenheight() - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")
        self.update_idletasks()
        hwnd = user32.GetParent(self.winfo_id())
        # Оставляем значок на панели задач, хотя системной рамки нет
        style = user32.GetWindowLongW(hwnd, -20)
        user32.SetWindowLongW(hwnd, -20, (style & ~0x80) | 0x40000)
        self.withdraw()
        self.deiconify()
        self.update_idletasks()
        hwnd = user32.GetParent(self.winfo_id())
        user32.SetWindowRgn(hwnd, gdi32.CreateRoundRectRgn(0, 0, w + 1, h + 1, 36, 36), True)

    def grab_window(self, event):
        self.offset = (event.x_root - self.winfo_x(), event.y_root - self.winfo_y())

    def drag_window(self, event):
        self.geometry(f"+{event.x_root - self.offset[0]}+{event.y_root - self.offset[1]}")

    def label(self, text, size, color, weight="normal"):
        tk.Label(self, text=text, bg=BG, fg=color, font=("Segoe UI", size, weight)).pack(anchor="w", pady=2)

    def choose(self):
        folder = filedialog.askdirectory()
        if folder:
            self.path.set(str(Path(folder) / "Verstak"))

    def step(self, value, status="Установка…"):
        self.bar.itemconfig("status", text="Готово" if value == 100 else status)
        self.bar.itemconfig("percent", text=f"{value}%")
        self.bar.delete("fill")
        self.bar.create_line(20, 33, 20 + 560 * value / 100, 33, width=4,
                             capstyle="round", fill=LIGHT, tags="fill")
        self.update_idletasks()

    def get_app(self, exe):
        """Копирует этот же файл в папку установки, чтобы окно не зависало, в потоке."""
        source, verb = Path(sys.executable), "Копирование"
        state = {"done": 0, "total": 0, "error": None}

        def work():
            try:
                fetch(source, exe, lambda done, total: state.update(done=done, total=total))
            except Exception as error:  # передаём в главный поток
                state["error"] = error

        worker = threading.Thread(target=work, daemon=True)
        worker.start()
        while worker.is_alive():
            done, total = state["done"], state["total"]
            size = f"{done / 1048576:.1f}" + (f" из {total / 1048576:.1f}" if total else "") + " МБ"
            self.step(min(90, done * 90 // total) if total else 0, f"{verb}… {size}")
            self.update()
            worker.join(0.03)
        if state["error"]:
            raise OSError(f"{verb} не удалось: {state['error']}")

    def install(self):
        if not getattr(sys, "frozen", False):
            messagebox.showerror("Это не готовый установщик", "Скачайте VerstakSetup.exe из раздела Releases.")
            return
        self.button.config(text="Установка…", state="disabled", disabledforeground="#ffffff")
        self.update_idletasks()
        try:
            target = Path(self.path.get())
            target.mkdir(parents=True, exist_ok=True)
            exe = target / "Verstak.exe"
            self.get_app(exe)
            (target / "mods_library").mkdir(exist_ok=True)
            self.step(95)
            if self.link.get():
                try:
                    shortcuts(exe)
                except (OSError, subprocess.CalledProcessError) as error:
                    messagebox.showwarning(
                        "Без ярлыков", "Программа установлена, но ярлыки создать не удалось.\n"
                        f"Запускать можно отсюда: {exe}\n\n{error}")
            self.step(100)
            for i in range(20, -1, -1):
                self.after(300 if i == 20 else 15)
                self.attributes("-alpha", i / 20)
                self.update()
            if self.start.get():
                os.startfile(exe)
            self.destroy()
        except (OSError, subprocess.CalledProcessError) as error:
            import traceback
            where = traceback.extract_tb(error.__traceback__)[-1]
            messagebox.showerror("Не получилось (сборка 4)",
                                 f"{error}\n\nСтрока {where.lineno}: {where.line}")
            self.button.config(text="Повторить", state="normal")


# ===== Предпросмотр прицела и трассеров =====


PANEL, EDGE, TILE = "#141416", "#27272b", "#0f0f11"
AIM_GOLD = "#e8c468"
COLORS = ("#ffffff", "#3cff14", "#00e5ff", "#ff2bd1", "#ffe600", "#ff3b3b", "#d1b47a")
SHAPES = ("Точка", "Крест", "Крест + точка", "Крест с зазором", "Т-образный",
          "Круг", "Круг + точка", "Круг + крест", "Кольцо с разрывами", "Квадрат",
          "Ромб", "Треугольник", "Шеврон", "Звезда", "Косой крест",
          "Скобки", "Четыре точки", "Жирный плюс", "Планета", "Снайпер")
DEFAULT = {"shape": "Крест + точка", "color": "#ffffff", "size": 5, "width": 2, "gap": 3,
           "dot": 0, "outline": 1}
SLIDERS = (("size", "Размер", 1, 20), ("width", "Толщина", 1, 6), ("gap", "Зазор", 0, 15),
           ("dot", "Точка в центре", 0, 5), ("outline", "Обводка", 0, 3))


def heading(app, title):
    for value, size, color in ((tr(title), 18, INK), (tr("Только предпросмотр: в игре ничего не меняется."), 9, MUTE)):
        tk.Label(app.body, text=value, bg=BG, fg=color, font=("Segoe UI", size, "bold")).pack(anchor="w")


def panel(app, w, h, pady=4):
    """Блок с закруглённым контуром, чтобы не сливался с фоном."""
    box = tk.Canvas(app.body, width=w, height=h, bg=BG, highlightthickness=0)
    box.back = pill(w, h, PANEL, radius=14, edge=EDGE)
    box.create_image(0, 0, image=box.back, anchor="nw")
    box.pack(anchor="w", pady=pady)
    return box


def draw(canvas, cx, cy, data, zoom, tag="aim", color=None):
    """Рисует прицел: сначала чёрная обводка, поверх неё цвет."""
    s, w, g = data["size"] * zoom, data["width"] * zoom, data["gap"] * zoom
    shape, color = data["shape"], color or data["color"]
    layers = [(data["outline"] * zoom, "#000000")] if data["outline"] else []
    for extra, fill in layers + [(0, color)]:
        width = w + 2 * extra

        def line(*p, thick=width):
            canvas.create_line(*[v + (cx if i % 2 == 0 else cy) for i, v in enumerate(p)],
                               fill=fill, width=thick, capstyle="projecting" if extra else "butt",
                               tags=tag)

        def oval(x, y, r, filled=False):
            r += extra if filled else 0
            canvas.create_oval(cx + x - r, cy + y - r, cx + x + r, cy + y + r,
                               fill=fill if filled else "", outline="" if filled else fill,
                               width=width, tags=tag)

        def cross(inner, outer, up=True, thick=width):
            line(-outer, 0, -inner, 0, thick=thick)
            line(inner, 0, outer, 0, thick=thick)
            line(0, inner, 0, outer, thick=thick)
            if up:
                line(0, -outer, 0, -inner, thick=thick)

        def diagonal(inner, outer):
            for x, y in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
                line(x * inner, y * inner, x * outer, y * outer)

        r = g + s
        if shape == "Крест":
            cross(0, r)
        elif shape in ("Крест + точка", "Крест с зазором"):
            cross(g if shape == "Крест + точка" else g + 2 * zoom, r)
        elif shape == "Т-образный":
            cross(g, r, up=False)
        elif shape in ("Круг", "Круг + точка", "Круг + крест"):
            oval(0, 0, r)
            if shape == "Круг + крест":
                cross(r - 2 * zoom, r + s)
        elif shape == "Кольцо с разрывами":
            for start in (20, 110, 200, 290):
                canvas.create_arc(cx - r, cy - r, cx + r, cy + r, start=start, extent=50,
                                  style="arc", outline=fill, width=width, tags=tag)
        elif shape == "Квадрат":
            line(-r, -r, r, -r, r, r, -r, r, -r, -r)
        elif shape == "Ромб":
            line(0, -r, r, 0, 0, r, -r, 0, 0, -r)
        elif shape == "Треугольник":
            line(0, -r, r, r * .7, -r, r * .7, 0, -r)
        elif shape == "Шеврон":
            line(-r, r * .7, 0, 0, r, r * .7)
        elif shape == "Звезда":
            q = r * .25
            points = (0, -r, q, -q, r, 0, q, q, 0, r, -q, q, -r, 0, -q, -q)
            canvas.create_polygon(*[v + (cx if i % 2 == 0 else cy) for i, v in enumerate(points)],
                                  fill=fill, outline=fill, width=2 * extra, tags=tag)
        elif shape == "Косой крест":
            diagonal(g, r)
        elif shape == "Скобки":
            for side in (-1, 1):
                line(side * r * .5, -r, side * r, -r, side * r, r, side * r * .5, r)
        elif shape == "Четыре точки":
            for x, y in ((r, 0), (-r, 0), (0, r), (0, -r)):
                oval(x, y, w * .8, True)
        elif shape == "Жирный плюс":
            cross(g, r, thick=w * 2 + 2 * extra)
        elif shape == "Планета":
            oval(0, 0, r * .45, True)
            canvas.create_oval(cx - r * 1.3, cy - r * .45, cx + r * 1.3, cy + r * .45,
                               outline=fill, width=max(1, width / 2), tags=tag)
        elif shape == "Снайпер":
            oval(0, 0, r)
            cross(r * .5, r * 1.5)

        dot = data["dot"] * zoom
        if shape in ("Точка", "Крест + точка", "Круг + точка", "Снайпер"):
            dot = max(dot, w * .75)
        if dot:
            oval(0, 0, dot, True)


def animate(canvas, state, key, goal, paint):
    """Плавно ведёт state[key] к goal, перерисовывая на каждом шаге."""
    state["goal_" + key] = goal
    if state.get("job_" + key):
        return

    def step():
        state["job_" + key] = None
        if not canvas.winfo_exists():
            return
        left = state["goal_" + key] - state[key]
        state[key] = state["goal_" + key] if abs(left) < .02 else state[key] + left * .3
        paint()
        if state[key] != state["goal_" + key]:
            state["job_" + key] = canvas.after(16, step)

    step()


def swatches(app, parent, current, pick):
    row = tk.Canvas(parent, width=760, height=34, bg=BG, highlightthickness=0)
    row.pack(anchor="w", pady=2)
    row.images = []
    chosen = [current]
    for i, color in enumerate(COLORS):
        x, tag = 2 + i * 38, f"c{i}"
        row.images.append(pill(24, 24, color))
        row.create_oval(x, 2, x + 30, 32, outline=AIM_GOLD, width=2, tags=(f"ring{i}", "ring"),
                        state="normal" if color == current else "hidden")
        row.create_image(x + 3, 5, image=row.images[-1], anchor="nw", tags=tag)

        def click(e, value=color, index=i):
            chosen[0] = value
            row.itemconfig("ring", state="hidden")
            row.itemconfig(f"ring{index}", state="normal")
            pick(value)

        row.tag_bind(tag, "<Button-1>", click)
        row.tag_bind(tag, "<Enter>", lambda e: row.config(cursor="hand2"))
        row.tag_bind(tag, "<Leave>", lambda e: row.config(cursor=""))


def crosshair(app):
    data = {**DEFAULT, **app.saved("crosshair")}
    if data["shape"] not in SHAPES:
        data["shape"] = DEFAULT["shape"]
    heading(app, "Прицел")
    view = panel(app, 760, 130)

    def redraw():
        view.delete("aim")
        view.delete("zoom")
        draw(view, 380, 65, data, 1)
        big = 4 if data["size"] + data["gap"] <= 7 else 2 if data["size"] + data["gap"] <= 16 else 1
        draw(view, 692, 58, data, big, "zoom")

    view.create_rectangle(634, 8, 750, 108, fill=TILE, outline=EDGE)
    view.create_text(692, 118, text=tr("ЛУПА"), fill=MUTE, font=("Segoe UI", 8))

    grid = tk.Canvas(app.body, width=760, height=212, bg=BG, highlightthickness=0)
    grid.pack(anchor="w", pady=2)
    normal = [pill(146, 48, TILE, radius=11, edge=mix(EDGE, AIM_GOLD, i / 8)) for i in range(9)]
    tiles = {}

    def paint_tile(name):
        state, back, label = tiles[name]
        grid.itemconfig(back, image=normal[round(state["level"])])
        grid.itemconfig(label, fill=mix(MUTE, AIM_GOLD, state["level"] / 8))

    def glow(name, hover):
        goal = 8 if name == data["shape"] else 4 if hover else 0
        animate(grid, tiles[name][0], "level", goal, lambda: paint_tile(name))
        grid.config(cursor="hand2" if hover else "")

    def choose(name):
        old, data["shape"] = data["shape"], name
        app.save(crosshair=data)
        glow(old, False)
        glow(name, True)
        redraw()

    for i, name in enumerate(SHAPES):
        x, y, tag = i % 5 * 153, i // 5 * 53, f"s{i}"
        level = 8 if name == data["shape"] else 0
        back = grid.create_image(x, y, image=normal[level], anchor="nw", tags=tag)
        icon = {**DEFAULT, "shape": name, "size": 4, "gap": 2, "width": 2, "outline": 0}
        draw(grid, x + 73, y + 18, icon, 1, tag)
        label = grid.create_text(x + 73, y + 38, text=tr(name), fill=mix(MUTE, AIM_GOLD, level / 8),
                                 font=("Segoe UI", 8, "bold"), tags=tag)
        tiles[name] = ({"level": level}, back, label)
        grid.tag_bind(tag, "<Button-1>", lambda e, n=name: choose(n))
        grid.tag_bind(tag, "<Enter>", lambda e, n=name: glow(n, True))
        grid.tag_bind(tag, "<Leave>", lambda e, n=name: glow(n, False))

    def pick_color(color):
        data["color"] = color
        app.save(crosshair=data)
        redraw()

    swatches(app, app.body, data["color"], pick_color)
    box = panel(app, 760, 132)
    box.images = [pill(18, 18, "#ffffff", bg=PANEL), pill(24, 24, "#ffffff", bg=PANEL, edge=AIM_GOLD)]
    for i, (key, label, low, high) in enumerate(SLIDERS):
        slider(app, box, 20 + i % 2 * 380, 10 + i // 2 * 40, 340, data, key, tr(label), low, high, redraw)
    redraw()


def slider(app, box, x, y, width, data, key, label, low, high, changed):
    """Жёлтый ползунок: кружок плавно едет за мышью."""
    tag, line_y = f"sl_{key}", y + 27
    state = {"pos": (data[key] - low) / (high - low)}
    box.create_text(x, y + 8, text=label, anchor="w", fill=INK, font=("Segoe UI", 10, "bold"))
    number = box.create_text(x + width, y + 8, anchor="e", fill=AIM_GOLD, font=("Consolas", 10))
    box.create_line(x, line_y, x + width, line_y, width=6, capstyle="round", fill="#2a2a2f", tags=tag)
    bar = box.create_line(x, line_y, x, line_y, width=6, capstyle="round", fill=AIM_GOLD, tags=tag)
    knob = box.create_image(x, line_y, image=box.images[0], tags=tag)
    # Невидимая полоса пошире, чтобы по ползунку было легко попасть
    box.create_rectangle(x - 10, line_y - 11, x + width + 10, line_y + 11, outline="", fill="", tags=tag)

    def paint():
        px = x + width * state["pos"]
        box.coords(bar, x, line_y, px, line_y)
        box.coords(knob, px, line_y)
        box.itemconfig(number, text=f"{data[key]} px")

    def move(event):
        share = min(max((event.x - x) / width, 0), 1)
        value = round(low + share * (high - low))
        if value != data[key]:
            data[key] = value
            changed()
            box.itemconfig(number, text=f"{value} px")
        if app.animate:
            animate(box, state, "pos", (value - low) / (high - low), paint)
        else:
            state["pos"] = (value - low) / (high - low)
            paint()

    def inside(value):
        box.itemconfig(knob, image=box.images[1 if value else 0])
        box.config(cursor="hand2" if value else "")

    box.tag_bind(tag, "<Button-1>", move)
    box.tag_bind(tag, "<B1-Motion>", move)
    box.tag_bind(tag, "<ButtonRelease-1>", lambda e: app.save(crosshair=data))
    box.tag_bind(tag, "<Enter>", lambda e: inside(True))
    box.tag_bind(tag, "<Leave>", lambda e: inside(False))
    paint()


def tracers(app):
    color = app.saved("tracer").get("color", COLORS[0])
    heading(app, "Трассеры")
    view = tk.Canvas(app.body, width=760, height=220, bg="#0f0f11", highlightthickness=1,
                     highlightbackground=EDGE)
    view.pack(anchor="w", pady=8)
    for x1, y1, x2, y2 in ((40, 180, 520, 70), (160, 200, 700, 90), (60, 90, 420, 40)):
        view.create_line(x1, y1, x2, y2, fill=color, width=3, capstyle="round")

    def pick(value):
        app.save(tracer={"color": value})
        app.open("Трассеры")

    swatches(app, app.body, color, pick)


# ===== Меню программы =====


APP = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
LIBRARY = APP / "mods_library"
CONFIG = APP / "config.json"
LOG = APP / "verstak.log"
VERSION = "2.0"
ASSETS = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
DELAY = 90  # пауза между кадрами фона, мс
KEY_FORMAT = re.compile(r"VRS(-[A-Z0-9]{5}){4}")
# Впишите свои ссылки: пока строка пустая, кнопка сообщает, что ссылка не задана
BUY_URL = TELEGRAM_URL = SITE_URL = ""
GREEN = "#7ed9a0"


def read_json(path):
    return json.loads(path.read_text("utf-8")) if path.exists() else {}


def write_json(path, data):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")
    os.replace(tmp, path)


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_copy(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".tmp")
    shutil.copy2(src, tmp)
    os.replace(tmp, dst)


def remove(game, name):
    store = game / "_verstak"
    state = read_json(store / "state.json")
    skipped = 0
    for rel, info in state.pop(name, {}).items():
        dst = game / rel
        backup = store / "backup" / rel
        # Если файл изменился (например, игру обновили), не трогаем его
        if not dst.exists() or digest(dst) != info["hash"]:
            skipped += 1
        elif info["backup"]:
            safe_copy(backup, dst)
            backup.unlink()
        else:
            dst.unlink()
    write_json(store / "state.json", state)
    return skipped


PANEL, EDGE = "#141416", "#27272b"
GOLD, GOLD_BG = "#d1b47a", "#2b261b"
# Боковая панель: (значок, название); строка без значка — заголовок группы
MENU = [("⌂", "Главная"), ("≡", "Все моды"), ("", "Оружие и эффекты"),
        ("⌖", "Оружие"), ("♪", "Звуки"), ("✳", "Эффекты"), ("⁄", "Трассеры"),
        ("", "Экран и прицел"), ("✛", "Прицел"), ("▣", "Интерфейс"),
        ("", "Мир и персонаж"), ("☁", "Небо и мир"), ("❄", "Зима"), ("♟", "Одежда"),
        ("✒", "Тату"), ("⛍", "Транспорт"), ("◔", "Оптимизация")]
CATEGORIES = [name for icon, name in MENU[3:] if icon]
CARDS = {}


def card(parent, w, h, radius=16):
    """Закруглённый блок; картинка создаётся один раз и запоминается."""
    canvas = tk.Canvas(parent, width=w, height=h, bg=BG, highlightthickness=0)
    if (w, h) not in CARDS:
        CARDS[w, h] = pill(w, h, PANEL, radius=radius)
    canvas.create_image(0, 0, image=CARDS[w, h], anchor="nw")
    return canvas


def write(canvas, x, y, value, size=11, color=INK, bold=False):
    canvas.create_text(x, y, text=value, anchor="w", fill=color,
                       font=("Segoe UI", size, "bold" if bold else "normal"))


def canvas_button(canvas, x, y, w, label, color, command, ink="#ffffff"):
    tag = f"b{x}_{y}"
    canvas.images = getattr(canvas, "images", []) + [pill(w, 40, color, bg=PANEL)]
    canvas.create_image(x, y, image=canvas.images[-1], anchor="nw", tags=tag)
    canvas.create_text(x + w / 2, y + 20, text=label, fill=ink,
                       font=("Segoe UI", 10, "bold"), tags=tag)
    if command is None:
        return
    canvas.tag_bind(tag, "<Button-1>", lambda e: command())
    canvas.tag_bind(tag, "<Enter>", lambda e: canvas.config(cursor="hand2"))
    canvas.tag_bind(tag, "<Leave>", lambda e: canvas.config(cursor=""))


def fade_in(window, step=0):
    if not getattr(window, "animate", True):
        step = 16
    window.attributes("-alpha", step / 16)
    if step < 16:
        window.after(15, fade_in, window, step + 1)


def text(parent, value, size=11, color=INK, bold=False, **pack):
    label = tk.Label(parent, text=value, bg=parent["bg"], fg=color, justify="left",
                     font=("Segoe UI", size, "bold" if bold else "normal"))
    label.pack(**(pack or {"anchor": "w"}))
    return label


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Верстак")
        self.configure(bg=BG)
        config = read_json(CONFIG)
        self.animate = config.get("animation", True)
        set_language(config.get("language", "auto"))
        for folder in CATEGORIES:
            (LIBRARY / folder).mkdir(parents=True, exist_ok=True)
        self.game = read_json(CONFIG).get("game", "")
        self.page, self.first = "Главная", 0
        self.frames, self.stage = [], None
        self.splash()

    def splash(self):
        box = tk.Frame(self, bg=BG, width=360, height=180)
        box.pack_propagate(False)
        box.pack()
        logo = tk.Canvas(box, width=64, height=60, bg=BG, highlightthickness=0)
        logo.pack(pady=(16, 0))
        for r, color, width in ((27, GOLD, 6), (13, INK, 5)):
            h = r * .866
            logo.create_polygon(32 - r, 30, 32 - r / 2, 30 - h, 32 + r / 2, 30 - h, 32 + r, 30,
                                32 + r / 2, 30 + h, 32 - r / 2, 30 + h,
                                outline=color, fill="", width=width)
        text(box, "Верстак", 24, LIGHT, True, pady=(4, 10))
        line = tk.Canvas(box, width=200, height=8, bg=BG, highlightthickness=0)
        line.pack()

        def run(i=0):
            line.delete("all")
            line.create_line(4, 4, 196, 4, width=4, capstyle="round", fill=FIELD)
            line.create_line(4, 4, 4 + 192 * i / 60, 4, width=4, capstyle="round", fill=LIGHT)
            if i < 60:
                self.after(16, run, i + 1)
            else:
                box.destroy()
                self.build()

        self.after(10, self.show)
        self.after(50, run, 0 if self.animate else 60)

    def show(self):
        self.attributes("-alpha", 0)
        Setup.round_window(self)
        fade_in(self)

    def build(self):
        root = tk.Frame(self, bg=BG, width=1000, height=660)
        root.pack_propagate(False)
        root.pack()
        head = tk.Frame(root, bg=BG, height=48)
        head.pack(fill="x", padx=14)
        head.pack_propagate(False)
        rounded(head, "✕", 30, 30, FIELD, INK, self.destroy).pack(side="right")
        tk.Button(head, text="—", command=self.minimize, bg=BG, fg=MUTE, activebackground=FIELD,
                  activeforeground=INK, bd=0, highlightthickness=0, cursor="hand2",
                  font=("Segoe UI", 11), width=3).pack(side="right", padx=8)
        self.badge = tk.Label(head, bg=BG, fg=MUTE, font=("Segoe UI", 9))
        self.badge.pack(side="right")
        title = text(head, "Верстак", 14, LIGHT, True, side="left")
        for widget in (head, title):
            widget.bind("<ButtonPress-1>", lambda e: Setup.grab_window(self, e))
            widget.bind("<B1-Motion>", lambda e: Setup.drag_window(self, e))
        self.side = tk.Canvas(root, width=190, height=532, bg=BG, highlightthickness=0)
        self.side.pack(side="left", anchor="n", padx=(10, 0))
        self.side_main, self.root_frame = self.side, root
        self.side.active = pill(186, 27, FIELD, radius=9)
        self.body = tk.Frame(root, bg=BG)
        self.body.pack(side="left", fill="both", expand=True, padx=20, pady=8)
        self.open(self.page)
        # Заново подгоняем размер и скругление под главное окно
        self.show()

    def valid(self):
        return bool(self.game) and game_exe(self.game) is not None

    def installed(self):
        return read_json(Path(self.game) / "_verstak" / "state.json") if self.valid() else {}

    def open(self, page):
        self.page = page
        if self.stage:
            self.stage.destroy()
            self.stage, self.side = None, self.side_main
        self.draw_menu()
        for child in self.body.winfo_children():
            child.destroy()
        self.update_badge()
        pages = {"Главная": self.home, "Установленные": self.overview, "Настройки": self.settings,
                 "Профиль": self.profile,
                 "Прицел": lambda: crosshair(self), "Трассеры": lambda: tracers(self)}
        pages.get(page, self.mods)()

    def draw_menu(self):
        side, y = self.side, 4
        side.delete("all")
        for icon, name in MENU:
            if not icon:
                write(side, 14, y + 12, tr(name), 8, MUTE, True)
                y += 25 if name else 10
                continue
            self.menu_button(y, icon, name)
            y += 27

        # Три кнопки внизу: установленные, профиль, настройки
        for x, name in ((0, "Установленные"), (64, "Профиль"), (128, "Настройки")):
            self.quick_button(x, name)
        side.create_text(93, 518, text=f"verstak  ·  v{VERSION}", fill=MUTE, font=("Segoe UI", 8))

    def menu_button(self, y, icon, name):
        side, tag, active = self.side, f"m{y}", name == self.page
        if not hasattr(side, "glow"):
            clear = side is self.stage
            side.glow = [pill(186, 27, mix(BG, GOLD_BG, i / 8), radius=9, bg=None if clear else BG)
                         for i in range(9)]
        back = side.create_image(0, y, image=side.glow[8 if active else 0], anchor="nw", tags=tag)
        bar = side.create_line(4, y + 7, 4, y + 20, width=3, capstyle="round",
                               fill=GOLD if active else BG, tags=tag)
        sign = side.create_text(24, y + 13, text=icon, font=("Segoe UI Symbol", 11), tags=tag)
        label = side.create_text(44, y + 13, text=tr(name), anchor="w",
                                 font=("Segoe UI", 10, "bold"), tags=tag)

        def paint(level):
            side.itemconfig(back, image=side.glow[level],
                            state="hidden" if side is self.stage and not level else "normal")
            side.itemconfig(bar, fill=mix(BG, GOLD, level / 8))
            side.itemconfig(sign, fill=mix(LIGHT, GOLD, level / 8))
            side.itemconfig(label, fill=mix(INK, GOLD, level / 8))

        self.animate_hover(tag, back, paint, name, active)

    def animate_hover(self, tag, item, paint, name, active):
        """Плавная жёлтая подсветка при наведении; выбранная кнопка горит всегда."""
        side = self.side
        level = goal = 8 if active else 0
        job = None

        def step():
            nonlocal level, job
            job = None
            if level != goal and side.type(item):
                level = goal if not self.animate else level + (1 if goal > level else -1)
                paint(level)
                job = side.after(18, step)

        def hover(inside):
            nonlocal goal
            goal = 8 if inside or active else 0
            side.config(cursor="hand2" if inside else "")
            if job is None:
                step()

        paint(level)
        side.tag_bind(tag, "<Enter>", lambda e: hover(True))
        side.tag_bind(tag, "<Leave>", lambda e: hover(False))
        side.tag_bind(tag, "<Button-1>", lambda e: self.go(name))

    def quick_button(self, x, name):
        side, tag, active = self.side, f"q{x}", name == self.page
        frames = [pill(58, 34, mix(PANEL, GOLD_BG, i / 8), radius=11, bg=None if side is self.stage else BG)
                  for i in range(9)]
        side.quick = getattr(side, "quick", {})
        side.quick[name] = frames
        back = side.create_image(x, 468, image=frames[8 if active else 0], anchor="nw", tags=tag)
        cx, cy = x + 29, 485
        lines, rings = f"l{x}", f"o{x}"

        def line(*points, width=2):
            side.create_line(*points, width=width, capstyle="round", joinstyle="round",
                             tags=(tag, lines))

        def ring(r):
            side.create_oval(cx - r, cy - r, cx + r, cy + r, width=2, tags=(tag, rings))

        if name == "Установленные":
            for dy in (-6, 0, 6):
                line(cx - 3, cy + dy, cx + 8, cy + dy)
                line(cx - 8, cy + dy, cx - 7, cy + dy, width=3)
        elif name == "Профиль":
            line(cx - 8, cy - 8, cx + 4, cy - 8, cx + 8, cy - 4, cx + 8, cy + 8,
                 cx - 8, cy + 8, cx - 8, cy - 8)
            line(cx - 4, cy - 7, cx - 4, cy - 3, cx + 2, cy - 3, cx + 2, cy - 7)
            line(cx - 4, cy + 7, cx - 4, cy + 2, cx + 4, cy + 2, cx + 4, cy + 7)
        else:
            ring(6)
            ring(2)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (-.7, .7),
                           (.7, -.7), (-.7, -.7)):
                line(cx + 7 * dx, cy + 7 * dy, cx + 9 * dx, cy + 9 * dy, width=3)

        def paint(level):
            color = mix("#aab1c9", GOLD, level / 8)
            side.itemconfig(back, image=frames[level])
            side.itemconfig(lines, fill=color)
            side.itemconfig(rings, outline=color)

        self.animate_hover(tag, back, paint, name, active)

    def profile(self):
        saved = read_json(CONFIG).get("profile", [])
        text(self.body, tr("Профиль"), 18, bold=True)
        text(self.body, tr("Модов в сохранённом наборе: {}", len(saved)), color=MUTE)
        self.button(tr("Сохранить текущий набор"), self.save_profile, 260)
        if saved:
            self.button(tr("Применить профиль"), self.apply_profile, 260)

    def saved(self, key):
        return read_json(CONFIG).get(key, {})

    def chosen(self):
        """Выбор в меню. Хранится только в config.json, игра не меняется."""
        return read_json(CONFIG).get("chosen", [])

    def save_profile(self):
        self.save(profile=self.chosen())
        self.open("Профиль")

    def apply_profile(self):
        self.save(chosen=read_json(CONFIG).get("profile", []))
        self.open(self.page)

    def go(self, page):
        self.first = 0
        self.open(page)

    def button(self, value, command, width=200):
        rounded(self.body, value, width, 40, ACC, "#ffffff", command).pack(anchor="w", pady=8)

    def minimize(self):
        try:
            import ctypes
            from ctypes import wintypes
            user32 = ctypes.WinDLL("user32")
            user32.GetParent.restype = wintypes.HWND
            user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
            user32.ShowWindow(user32.GetParent(self.winfo_id()), 6)
        except (AttributeError, OSError):
            self.iconify()

    def update_badge(self):
        config = read_json(CONFIG)
        name = config.get("name") or os.environ.get("USERNAME") or tr("Игрок")
        self.badge.config(text=f"{name[:24]} · {tr('ключ сохранён' if config.get('key') else 'без ключа')}")

    def load_frames(self):
        if not self.frames:
            self.frames = [tk.PhotoImage(file=str(path)) for path in sorted((ASSETS / "bg").glob("*.gif"))]
        return self.frames

    def play_gif(self, canvas, item, i=0):
        if canvas.winfo_exists() and self.animate and self.state() != "iconic":
            canvas.itemconfig(item, image=self.frames[i])
            i = (i + 1) % len(self.frames)
        if canvas.winfo_exists() and self.animate:
            canvas.after(DELAY, self.play_gif, canvas, item, i)

    def launch(self):
        def start():
            # Только через Easy Anti-Cheat: напрямую ROB RUN.exe не запускаем
            for name in ("start_protected_game.exe",):
                exe = Path(self.game) / name
                if exe.exists():
                    os.startfile(exe, cwd=self.game)
                    return

        self.run(start)

    def link(self, canvas, x, y, label, command, size=11, color=MUTE, anchor="center"):
        tag = f"h{x}_{y}"
        item = canvas.create_text(x, y, text=label, fill=color, anchor=anchor,
                                  font=("Segoe UI", size, "bold"), tags=tag)

        def enter(inside):
            canvas.itemconfig(item, fill=GOLD if inside else color)
            canvas.config(cursor="hand2" if inside else "")

        canvas.tag_bind(tag, "<Enter>", lambda e: enter(True))
        canvas.tag_bind(tag, "<Leave>", lambda e: enter(False))
        canvas.tag_bind(tag, "<Button-1>", lambda e: command())

    def home(self):
        """Главная: гифка на всё окно, меню и кнопки поверх неё."""
        state, ready, config = self.installed(), self.valid(), read_json(CONFIG)
        stage = tk.Canvas(self.root_frame, width=1000, height=660, bg=BG, highlightthickness=0)
        stage.images = []
        stage.place(x=0, y=0)
        # То же меню, что и на других страницах, только поверх фона
        self.stage = self.side = stage
        self.draw_menu()
        stage.move("all", 10, 48)
        if self.load_frames():
            back = stage.create_image(0, 0, image=self.frames[0], anchor="nw")
            stage.tag_lower(back)
            self.play_gif(stage, back)

        write(stage, 14, 24, "Верстак", 14, LIGHT, True)
        stage.create_text(892, 24, text=self.badge["text"], anchor="e", fill=INK, font=("Segoe UI", 9))
        self.link(stage, 924, 24, "—", self.minimize)
        self.link(stage, 970, 24, "✕", self.destroy, 12, INK)
        stage.bind("<ButtonPress-1>", lambda e: setattr(stage, "drag", e.y < 48)
                   or (e.y < 48 and Setup.grab_window(self, e)))
        stage.bind("<B1-Motion>", lambda e: getattr(stage, "drag", False) and Setup.drag_window(self, e))

        write(stage, 244, 110, "ВЕРСТАК", 9)
        write(stage, 242, 154, "ROB RUN", 38, bold=True)
        if ready:
            write(stage, 244, 200, tr("Сборка {}", game_build(self.game)), 9)
            write(stage, 244, 222, tr("Изменения можно откатить."), 9)
            self.chip(stage, 244, 248, 190, "▷  " + tr("ИГРАТЬ"), self.launch, "white", bg=None)
            self.chip(stage, 244, 290, 190, "↺  " + tr("Вернуть всё"),
                      self.reset if state else None, bg=None)
        else:
            write(stage, 244, 200, tr("Где установлена Rob Run?"), 11, bold=True)
            write(stage, 244, 224, tr("Выберите папку с ROB RUN.exe. Это нужно один раз."), 9)
            self.chip(stage, 244, 248, 190, tr("Выбрать папку"), self.choose, "white", bg=None)
            self.chip(stage, 244, 290, 190, tr("Найти через Steam"), self.find_steam, bg=None)

        used = sorted({n.split("/")[0] for n in state})
        interface = [n for n in state if n.startswith("Интерфейс/")]
        columns = (
            ("Игра", tr("Готова" if ready else "Не выбрана"),
             tr("сборка {}", game_build(self.game)) if ready else "—", ready),
            ("Моды", tr("В игре: {}", len(state)), ", ".join(tr(n) for n in used) or "—", bool(state)),
            ("Изменения", tr("Есть старые моды" if state else "Оригинал"),
             tr("уберите их в «Установленные»" if state else "файлы не менялись"), ready and not state),
            ("Интерфейс", tr("Изменён" if interface else "Как в игре"),
             tr("тема интерфейса игры"), bool(interface)),
        )
        for i, (title, value, note, good) in enumerate(columns):
            x = 238 + i * 188
            stage.create_oval(x, 409, x + 6, 415, outline="", fill=GREEN if good else MUTE)
            write(stage, x + 13, 412, tr(title), 8, MUTE)
            write(stage, x, 434, value, 10, bold=True)
            write(stage, x, 455, note if len(note) <= 26 else note[:25] + "…", 8, MUTE)
            if i:
                stage.create_line(x - 12, 406, x - 12, 460, fill="#45454c")

        icons = {name: icon for icon, name in MENU if icon}
        for i, page in enumerate(("Все моды", "Одежда", "Небо и мир", "Прицел", "Интерфейс", "Оптимизация")):
            x, y, tag = 220 + i % 3 * 256, 482 + i // 3 * 60, f"tile{i}"
            # Прозрачная картинка делает кликабельной всю плитку
            area = tk.PhotoImage(width=248, height=52)
            stage.images.append(area)
            stage.create_image(x, y, image=area, anchor="nw", tags=tag)
            stage.create_text(x + 24, y + 26, text=icons[page], fill=GOLD,
                              font=("Segoe UI Symbol", 13), tags=tag)
            label = stage.create_text(x + 46, y + 26, text=tr(page), anchor="w", fill=INK,
                                      font=("Segoe UI", 10, "bold"), tags=tag)
            stage.create_text(x + 226, y + 24, text="›", fill=MUTE, font=("Segoe UI", 14), tags=tag)

            def enter(inside, item=label):
                stage.itemconfig(item, fill=GOLD if inside else INK)
                stage.config(cursor="hand2" if inside else "")

            stage.tag_bind(tag, "<Enter>", lambda e, f=enter: f(True))
            stage.tag_bind(tag, "<Leave>", lambda e, f=enter: f(False))
            stage.tag_bind(tag, "<Button-1>", lambda e, n=page: self.go(n))

        write(stage, 222, 622, tr("Профили"), 9)
        self.chip(stage, 288, 606, 300, tr("Сохранить текущий набор как профиль"),
                  self.save_profile, bg=None)
        if config.get("profile"):
            self.chip(stage, 596, 606, 180, tr("Применить профиль"), self.apply_profile, bg=None)
        self.chip(stage, 892, 606, 86, tr("Все") + "  →", lambda: self.go("Профиль"), bg=None)

    def overview(self):
        """Страница «Установлено»: по строке на каждый раздел."""
        state, ready = self.installed(), self.valid()
        text(self.body, tr("Установлено"), 22, bold=True)
        text(self.body, tr("Что сейчас в игре. Убирайте по одному — остальное останется"), 9, MUTE)
        frame = self.panel(self.body, 760, 440, "")
        frame.pack(anchor="w", pady=(8, 0))
        rows = tk.Canvas(frame, width=740, height=424, bg=PANEL, highlightthickness=0, yscrollincrement=23)
        rows.images = []
        frame.create_window(8, 8, window=rows, anchor="nw")
        groups = [(c, [n for n in state if n.startswith(c + "/")]) for c in CATEGORIES]
        other = [n for n in state if n.split("/")[0] not in CATEGORIES]
        if other:
            groups.append(("Другое", other))
        for i, (category, mods) in enumerate(groups):
            y = i * 46
            label = rows.create_text(12, y + 23, text=tr(category), anchor="w", fill=INK,
                                     font=("Segoe UI", 10, "bold"))
            write(rows, rows.bbox(label)[2] + 10, y + 22,
                  "✓ " + tr("в игре") if mods else tr("не установлено"), 8, GREEN if mods else MUTE)
            target = "Все моды" if category == "Другое" else category
            self.chip(rows, 540, y + 7, 100, tr("Настроить"), lambda t=target: self.go(t))
            self.chip(rows, 654, y + 7, 76, tr("Убрать"),
                      (lambda m=mods: self.remove_many(m)) if mods else None, "danger")
        rows.config(scrollregion=(0, 0, 740, len(groups) * 46))

        def wheel(event):
            if rows.winfo_exists():
                rows.yview_scroll(-2 if event.num == 4 or event.delta > 0 else 2, "units")

        for event in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.bind_all(event, wheel)


        foot = tk.Canvas(self.body, width=760, height=34, bg=BG, highlightthickness=0)
        foot.images = []
        foot.pack(anchor="w", pady=(10, 0))
        write(foot, 2, 17, tr("Остались моды от прошлой версии." if state else "Игра не изменена."),
              9, GOLD if state else GREEN)
        self.chip(foot, 628, 1, 130, tr("Убрать всё"), self.reset if state else None, "danger", bg=BG)

    def remove_many(self, names):
        self.run(lambda: sum(remove(Path(self.game), n) for n in names))

    def key_window(self):
        window = tk.Toplevel(self)
        window.configure(bg=BG)
        box = tk.Canvas(window, width=460, height=560, bg=BG, highlightthickness=0)
        box.images = []
        box.pack()

        def close():
            window.grab_release()
            window.destroy()

        def center(y, value, size=9, color=INK, bold=False):
            return box.create_text(230, y, text=value, fill=color, width=410, justify="center",
                                   font=("Segoe UI", size, "bold" if bold else "normal"))

        for half, color in ((16, GOLD), (8, INK)):
            h = half * .866
            box.create_polygon(40 - half, 36, 40 - half / 2, 36 - h, 40 + half / 2, 36 - h, 40 + half, 36,
                               40 + half / 2, 36 + h, 40 - half / 2, 36 + h, outline=color, fill="", width=2)
        write(box, 66, 36, "ВЕРСТАК", 11, bold=True)
        write(box, 25, 108, tr("Ключ «Верстака»"), 18, bold=True)
        saved = read_json(CONFIG).get("key", "")
        name = read_json(CONFIG).get("name") or os.environ.get("USERNAME") or tr("Игрок")
        write(box, 25, 148, tr("Аккаунт: {}", name[:30]), 9)
        status = box.create_text(25, 182, anchor="w", fill=GOLD, width=410, font=("Segoe UI", 9),
                                 text=tr("Ключ сохранён. Сервер проверки не подключён." if saved
                                         else "Ключ не введён."))
        box.images.append(pill(420, 42, FIELD, radius=12, edge=GOLD))
        box.create_image(20, 204, image=box.images[-1], anchor="nw")
        value = tk.StringVar(value=saved)
        entry = tk.Entry(box, textvariable=value, bg=FIELD, fg=INK, insertbackground=INK,
                         relief="flat", bd=0, highlightthickness=0, font=("Consolas", 11))
        box.create_window(34, 225, window=entry, anchor="w", width=392)
        write(box, 25, 260, "VRS-XXXXX-XXXXX-XXXXX-XXXXX", 8, MUTE)

        def say(message):
            box.itemconfig(status, text=tr(message))

        def activate():
            key = value.get().strip().upper()
            if not KEY_FORMAT.fullmatch(key):
                return say("Неверный формат ключа.")
            self.save(key=key)
            value.set(key)
            self.update_badge()
            say("Ключ сохранён. Сервер проверки не подключён.")

        def visit(url):
            if not url:
                return say("Ссылка пока не задана.")
            os.startfile(url)

        def forget():
            self.save(key="")
            value.set("")
            self.update_badge()
            say("Ключ удалён.")

        def restore():
            close()
            self.reset()

        def done():
            close()
            self.open(self.page)

        self.chip(box, 20, 280, 420, tr("Активировать"), activate, "white", bg=BG)
        self.chip(box, 20, 324, 204, tr("Купить ключ"), lambda: visit(BUY_URL), bg=BG)
        self.chip(box, 236, 324, 204, tr("Проверить ещё раз"), activate, bg=BG)
        for x, y, anchor, label, command in (
                (25, 386, "w", "Бесплатная версия (Telegram)", lambda: visit(TELEGRAM_URL)),
                (435, 386, "e", "Профиль на сайте", lambda: visit(SITE_URL)),
                (435, 414, "e", "Удалить ключ", forget)):
            tag = f"link{x}_{y}"
            box.create_text(x, y, text=tr(label), anchor=anchor, fill=GOLD, font=("Segoe UI", 9), tags=tag)
            box.tag_bind(tag, "<Button-1>", lambda e, c=command: c())
            box.tag_bind(tag, "<Enter>", lambda e: box.config(cursor="hand2"))
            box.tag_bind(tag, "<Leave>", lambda e: box.config(cursor=""))
        self.chip(box, 20, 468, 240, "↺  " + tr("Вернуть игру в оригинал"),
                  restore if self.installed() else None, "danger", bg=BG)
        center(536, f"v{VERSION}", 8, MUTE)
        close_button = rounded(box, "✕", 30, 30, FIELD, INK, done)
        box.create_window(440, 36, window=close_button, anchor="e")
        window.bind("<Escape>", lambda e: done())
        box.bind("<ButtonPress-1>", lambda e: e.y < 70 and Setup.grab_window(window, e))
        box.bind("<B1-Motion>", lambda e: e.y < 70 and hasattr(window, "offset")
                 and Setup.drag_window(window, e))
        Setup.round_window(window)
        window.grab_set()
        entry.focus_force()
        return window

    def save(self, **values):
        write_json(CONFIG, {**read_json(CONFIG), **values})

    def panel(self, parent, w, h, title):
        box = tk.Canvas(parent, width=w, height=h, bg=BG, highlightthickness=0)
        box.images = [pill(w, h, PANEL, radius=14, edge=EDGE)]
        box.create_image(0, 0, image=box.images[0], anchor="nw")
        if title:
            write(box, 18, 25, tr(title), 11, bold=True)
        return box

    def chip(self, box, x, y, w, label, command, kind="line", bg=PANEL):
        """Кнопка-капсула: white — белая, line — контурная, danger — красная."""
        fill, edge, ink, lit = {
            "white": ("#ececee", None, "#111113", "#ffffff"),
            "line": ("#19191c", "#323237", INK, "#26262b"),
            "danger": ("#19191c", "#3d2229", "#ff9aa8", "#2a191e"),
        }[kind]
        if command is None:
            ink, edge = "#66666b", "#27272b"
        normal = pill(w, 32, fill, bg=bg, edge=edge)
        hover = pill(w, 32, lit, bg=bg, edge=GOLD if kind == "line" else edge)
        box.images += [normal, hover]
        tag = f"b{x}_{y}"
        back = box.create_image(x, y, image=normal, anchor="nw", tags=tag)
        box.create_text(x + w / 2, y + 16, text=label, fill=ink,
                        font=("Segoe UI", 9, "bold"), tags=tag)
        if command is None:
            return

        def enter(inside):
            box.itemconfig(back, image=hover if inside else normal)
            box.config(cursor="hand2" if inside else "")

        box.tag_bind(tag, "<Enter>", lambda e: enter(True))
        box.tag_bind(tag, "<Leave>", lambda e: enter(False))
        box.tag_bind(tag, "<Button-1>", lambda e: command())

    def toggle(self, box, x, y, on, command):
        box.images += [pill(40, 22, GOLD if on else "#3a3a40", 29 if on else 11, bg=PANEL,
                            knob_color="#141416" if on else "#ffffff")]
        tag = f"t{x}_{y}"
        box.create_image(x, y, image=box.images[-1], anchor="nw", tags=tag)
        box.tag_bind(tag, "<Button-1>", lambda e: command(not on))
        box.tag_bind(tag, "<Enter>", lambda e: box.config(cursor="hand2"))
        box.tag_bind(tag, "<Leave>", lambda e: box.config(cursor=""))

    def set_option(self, **values):
        self.save(**values)
        self.animate = read_json(CONFIG).get("animation", True)
        set_language(read_json(CONFIG).get("language", "auto"))
        self.open("Настройки")

    def settings(self):
        config, state, ready = read_json(CONFIG), self.installed(), self.valid()
        text(self.body, tr("Настройки"), 22, bold=True)
        text(self.body, tr("Управление программой и файлами игры"), 9, MUTE)

        row = tk.Frame(self.body, bg=BG)
        row.pack(anchor="w", pady=(8, 0))
        account = self.panel(row, 440, 150, "Аккаунт")
        account.pack(side="left")
        write(account, 18, 60, (config.get("name") or os.environ.get("USERNAME") or tr("Игрок"))[:32],
              10, bold=True)
        write(account, 18, 80, tr("Ключ: {} · модов установлено: {}",
                               "…" + config["key"][-5:] if config.get("key") else tr("не введён"), len(state)), 9, MUTE)
        self.chip(account, 18, 102, 130, tr("Изменить ключ"), self.key_window, "white")
        self.chip(account, 156, 102, 100, tr("Профиль"), lambda: self.go("Профиль"))

        app = self.panel(row, 310, 150, "Программа")
        app.pack(side="left", padx=(10, 0))
        chosen = config.get("language", "auto")
        shown = "Русский" if language == "ru" else "English"
        write(app, 18, 52, f"{tr('Язык')} · {shown}", 9, MUTE)
        app.images += [pill(280, 34, "#0f0f11", bg=PANEL, edge=EDGE),
                       pill(90, 28, "#35322d", bg="#0f0f11", edge="#56514a")]
        app.create_image(15, 66, image=app.images[-2], anchor="nw")
        for i, (value, label) in enumerate((("auto", "Windows"), ("ru", "Русский"), ("en", "English"))):
            x, tag = 18 + i * 92, f"lang_{value}"
            if value == chosen:
                app.create_image(x, 69, image=app.images[-1], anchor="nw", tags=tag)
            app.create_text(x + 45, 83, text=label, fill=INK if value == chosen else MUTE,
                            font=("Segoe UI", 9, "bold"), tags=tag)
            app.tag_bind(tag, "<Button-1>", lambda e, v=value: self.set_option(language=v))
            app.tag_bind(tag, "<Enter>", lambda e: app.config(cursor="hand2"))
            app.tag_bind(tag, "<Leave>", lambda e: app.config(cursor=""))
        write(app, 18, 124, tr("Анимация гифки"), 10, bold=True)
        self.toggle(app, 252, 113, self.animate, lambda on: self.set_option(animation=on))

        folder = self.panel(self.body, 760, 118, "Папка игры")
        folder.pack(anchor="w", pady=(8, 0))
        self.chip(folder, 404, 10, 156, tr("Выбрать папку…"), self.choose)
        self.chip(folder, 568, 10, 174, tr("Найти через Steam"), self.find_steam)
        path = self.game if len(self.game) <= 84 else "…" + self.game[-83:]
        folder.create_text(18, 54, text=path or tr("Не выбрана"), anchor="w", fill=MUTE,
                           font=("Consolas" if path else "Segoe UI", 9))

        back = self.panel(self.body, 760, 104, "Вернуть как было")
        back.pack(anchor="w", pady=(8, 0))
        write(back, 18, 49, tr("Моды применены. Откат вернёт оригинальные файлы."
                              if state else "Моды не установлены."), 9, MUTE)
        foreign = foreign_files(self.game, state) if ready else []
        self.chip(back, 18, 62, 160, tr("Вернуть оригинал"), self.reset if state else None, "danger")
        self.chip(back, 186, 62, 180, tr("Убрать чужие файлы"), self.clean if foreign else None)
        self.chip(back, 662, 62, 80, tr("Копии"), self.open_backups if ready else None)

        support = self.panel(self.body, 760, 104, "Файл для поддержки")
        support.pack(anchor="w", pady=(8, 0))
        write(support, 18, 49, tr("Скопируйте verstak.log и вставьте в чат поддержки."), 9, MUTE)
        self.chip(support, 18, 62, 160, tr("Скопировать файл"),
                  lambda: self.support(copy_file_to_clipboard), "white")
        self.chip(support, 186, 62, 180, tr("Показать в папке"),
                  lambda: self.support(show_in_folder))

        tk.Label(self.body, text=f"ВЕРСТАК   v{VERSION}     /     ROB RUN   {game_build(self.game)}",
                 bg=BG, fg=MUTE, font=("Consolas", 8)).pack(anchor="w", pady=(8, 0))

    def find_steam(self):
        path = find_steam_game()
        if path:
            self.use_game(path)
        else:
            messagebox.showinfo(tr("Внимание"), tr("Игра не найдена в библиотеках Steam."))

    def clean(self):
        files = foreign_files(self.game, self.installed())
        shown = "\n".join(p.relative_to(self.game).as_posix() for p in files[:12])
        if len(files) > 12:
            shown += f"\n… +{len(files) - 12}"
        if messagebox.askyesno(tr("Внимание"), tr("Убрать эти файлы? Они будут перенесены в _verstak\\removed:\n\n{}", shown)):
            self.run(lambda: move_away(self.game, files))

    def open_backups(self):
        def show():
            folder = Path(self.game) / "_verstak" / "backup"
            folder.mkdir(parents=True, exist_ok=True)
            os.startfile(folder)

        self.run(show)

    def support(self, action):
        log(LOG, f"version {VERSION}; game {self.game}; build {game_build(self.game)}; "
                       f"mods {list(self.installed())}")
        try:
            action(LOG)
        except (OSError, subprocess.CalledProcessError) as error:
            messagebox.showerror(tr("Не получилось"), str(error))

    def mods(self):
        state = self.chosen()
        found = set()
        for folder in (p for p in LIBRARY.iterdir() if p.is_dir()):
            if folder.name in CATEGORIES:
                found |= {f"{folder.name}/{m.name}" for m in folder.iterdir() if m.is_dir()}
            else:
                found.add(folder.name)
        here = LIBRARY / self.page if self.page in CATEGORIES else LIBRARY
        names = sorted(n for n in found
                       if self.page == "Все моды" or (self.page == "Установленные" and n in state) or n.startswith(self.page + "/"))
        text(self.body, tr(self.page), 18, bold=True)
        text(self.body, tr("Только меню: в игре ничего не меняется."), 9, MUTE)
        self.first = self.first if self.first < len(names) else 0
        if not names:
            text(self.body, tr("Здесь пока пусто. Добавьте папку с модом."), color=MUTE)
            self.button(tr("Открыть папку модов"), lambda: os.startfile(here), 220)
            self.button(tr("Обновить список"), lambda: self.open(self.page), 220)
        for name in names[self.first:self.first + 5 - (len(names) > 5)]:
            card = tk.Canvas(self.body, width=540, height=50, bg=BG, highlightthickness=0)
            card.image = pill(540, 50, FIELD, radius=14)
            card.create_image(0, 0, image=card.image, anchor="nw")
            card.create_text(18, 25, text=name.split("/")[-1][:50], anchor="w", fill=INK,
                             font=("Segoe UI", 11, "bold"))
            on = name in state
            image = pill(46, 24, GOLD if on else "#3a3a40", 34 if on else 12, bg=FIELD,
                         knob_color=BG if on else "#ffffff")
            switch = tk.Button(card, image=image, bg=FIELD, activebackground=FIELD, bd=0,
                               relief="flat", cursor="hand2",
                               command=lambda n=name, o=on: self.switch(n, o))
            switch.image = image
            switch.config(highlightthickness=0)
            card.create_window(520, 25, window=switch, anchor="e")
            card.pack(pady=3, anchor="w")
        if len(names) > 5:
            self.button(tr("Ещё моды"), self.more, 140)
        if self.installed():
            self.button(tr("Вернуть всё"), self.reset, 140)

    def more(self):
        self.first += 4
        self.open(self.page)

    def run(self, action):
        try:
            if action():
                messagebox.showwarning(tr("Внимание"), tr("Часть файлов изменилась или пропала. Проверьте целостность игры в её лаунчере."))
        except (OSError, ValueError) as error:
            log(LOG, f"error: {error}")
            messagebox.showerror(tr("Не получилось"), str(error))
        self.open(self.page)

    def switch(self, name, on):
        chosen = [n for n in self.chosen() if n != name]
        self.save(chosen=chosen if on else chosen + [name])
        self.open(self.page)

    def reset(self):
        self.run(lambda: sum(remove(Path(self.game), n) for n in list(self.installed())))

    def choose(self):
        path = filedialog.askdirectory()
        if not path:
            return
        if not game_exe(path):
            messagebox.showerror(tr("Не та папка"), tr("Здесь нет ROB RUN.exe."))
            return
        self.use_game(path)

    def use_game(self, path):
        if path != self.game:
            self.save(game=path, signature=signature(path))
        self.game = path
        log(LOG, f"game folder: {path}")
        self.open(self.page)


if __name__ == "__main__":
    installer = getattr(sys, "frozen", False) and "setup" in Path(sys.executable).stem.lower()
    (Setup if installer else App)().mainloop()
