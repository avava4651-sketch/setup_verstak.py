"""Верстак: установщик модов для Rob Run.

Моды лежат в папке "mods_library" рядом с программой:
mods_library/Название мода/...файлы так же, как в папке игры...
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

from PIL import Image, ImageOps, ImageTk

import preview
import tools
from layer import Layer
from tools import tr
from ui import font, icon
from video import Video
from setup_verstak import ACC, BG, FIELD, INK, LIGHT, MUTE, Setup, mix, pill, rounded

try:
    from build_info import BUILD  # номер сборки записывает GitHub Actions
except ImportError:
    BUILD = 0  # запуск из исходников: обновления не проверяются

APP = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
LIBRARY = APP / "mods_library"
CONFIG = APP / "config.json"
LOG = APP / "verstak.log"
VERSION = "2.4"
ASSETS = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
DELAY = 1000 // 60  # один кадр фона, мс
KEY_FORMAT = re.compile(r"VRS(-[A-Z0-9]{5}){4}")
# Впишите свои ссылки: пока строка пустая, кнопка сообщает, что ссылка не задана
SITE_URL = ""
TELEGRAM_URL = BUY_URL = "https://t.me/verstakkeys_bot"  # бесплатная версия и покупка ключа
GREEN = "#7ed9a0"
MAX_PROFILES = 8  # столько помещается в окне
SUPPORT_URL = TELEGRAM_URL  # впишите сюда свой чат поддержки
REPO = "avava4651-sketch/setup_verstak.py"
RELEASE_URL = f"https://github.com/{REPO}/releases/latest"


def latest_build():
    """Номер свежего релиза на GitHub; 0, если узнать не удалось."""
    try:
        url = f"https://api.github.com/repos/{REPO}/releases/latest"
        with urllib.request.urlopen(url, timeout=10) as answer:
            tag = json.load(answer).get("tag_name", "")
    except (OSError, ValueError):
        return 0
    found = re.fullmatch(r"build-(\d+)", tag)
    return int(found.group(1)) if found else 0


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


PANEL, EDGE = "#170f24", "#3b2a5e"
GOLD, GOLD_BG = "#a98bff", "#2a1f4a"
# Боковая панель: (значок, название); строка без значка — заголовок группы
MENU = [("home", "Главная"), ("grid", "Все моды"), ("", "Оружие и эффекты"),
        ("weapon", "Оружие"), ("sound", "Звуки"), ("spark", "Эффекты"), ("tracer", "Трассеры"),
        ("", "Экран и прицел"), ("aim", "Прицел"), ("layout", "Интерфейс"),
        ("", "Мир и персонаж"), ("cloud", "Небо и мир"), ("snow", "Зима"), ("shirt", "Одежда"),
        ("pen", "Тату"), ("car", "Транспорт"), ("gauge", "Оптимизация")]
CATEGORIES = [name for icon, name in MENU[3:] if icon]
CARDS = {}


def mod_info(folder):
    """Первая строка info.txt из папки мода."""
    try:
        with open(folder / "info.txt", encoding="utf-8-sig", errors="replace") as f:
            line = f.readline(200).strip()
    except OSError:
        return ""
    return line if len(line) <= 62 else line[:61] + "…"


@functools.lru_cache(maxsize=64)
def thumbnail(path, changed):
    """Миниатюра 72x44; changed сбрасывает кэш, когда файл заменили."""
    try:
        with Image.open(path) as image:
            return ImageTk.PhotoImage(ImageOps.fit(image.convert("RGB"), (72, 44), Image.LANCZOS))
    except (OSError, ValueError, Image.DecompressionBombError):
        return None


def mod_picture(folder):
    path = folder / "preview.png"
    try:
        return thumbnail(path, path.stat().st_mtime_ns)
    except OSError:
        return None


def card(parent, w, h, radius=16):
    """Закруглённый блок; картинка создаётся один раз и запоминается."""
    canvas = tk.Canvas(parent, width=w, height=h, bg=BG, highlightthickness=0)
    if (w, h) not in CARDS:
        CARDS[w, h] = pill(w, h, PANEL, radius=radius)
    canvas.create_image(0, 0, image=CARDS[w, h], anchor="nw")
    return canvas


def write(canvas, x, y, value, size=11, color=INK, bold=False):
    canvas.create_text(x, y, text=value, anchor="w", fill=color,
                       font=font(size, bold))


def canvas_button(canvas, x, y, w, label, color, command, ink="#ffffff"):
    tag = f"b{x}_{y}"
    canvas.images = getattr(canvas, "images", []) + [pill(w, 40, color, bg=PANEL)]
    canvas.create_image(x, y, image=canvas.images[-1], anchor="nw", tags=tag)
    canvas.create_text(x + w / 2, y + 20, text=label, fill=ink,
                       font=font(10, True), tags=tag)
    if command is None:
        return
    canvas.tag_bind(tag, "<Button-1>", lambda e: command())
    canvas.tag_bind(tag, "<Enter>", lambda e: canvas.config(cursor="hand2"))
    canvas.tag_bind(tag, "<Leave>", lambda e: canvas.config(cursor=""))


def frame(canvas, x, y, w, h, r=14, color=EDGE, tags=()):
    """Закруглённый контур без заливки: фон виден насквозь."""
    points = (x + r, y, x + r, y, x + w - r, y, x + w - r, y, x + w, y, x + w, y + r, x + w, y + r,
              x + w, y + h - r, x + w, y + h - r, x + w, y + h, x + w - r, y + h, x + w - r, y + h,
              x + r, y + h, x + r, y + h, x, y + h, x, y + h - r, x, y + h - r, x, y + r, x, y + r, x, y)
    canvas.create_polygon(*points, smooth=True, fill="", outline=color, width=1, tags=tags,
                          state="disabled")  # иначе рамка перехватывает клики по тому, что внутри


def fade_in(window, step=0):
    if not getattr(window, "animate", True):
        step = 16
    window.attributes("-alpha", step / 16)
    if step < 16:
        window.after(15, fade_in, window, step + 1)


def text(parent, value, size=11, color=INK, bold=False, **pack):
    label = tk.Label(parent, text=value, bg=parent["bg"], fg=color, justify="left",
                     font=font(size, bold))
    label.pack(**(pack or {"anchor": "w"}))
    return label


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Верстак")
        self.configure(bg=BG)
        try:  # точный таймер Windows, иначе выше 32 кадров в секунду не получится
            import ctypes
            ctypes.windll.winmm.timeBeginPeriod(1)
        except (AttributeError, OSError):
            pass
        config = read_json(CONFIG)
        self.animate = config.get("animation", True)
        tools.set_language(config.get("language", "auto"))
        for folder in CATEGORIES:
            (LIBRARY / folder).mkdir(parents=True, exist_ok=True)
        self.game = read_json(CONFIG).get("game", "")
        self.page, self.first, self.query = "Главная", 0, ""
        self.only = False  # фильтр «только выбранные»
        self.search = None
        self.bind("<Control-KeyPress>", self.find_key)
        self.bind("<Escape>", lambda e: self.page != "Главная" and self.go("Главная"))
        self.video, self.stage = None, None
        self.new_build = 0
        self.splash()
        if BUILD:
            self.check_update()

    def check_update(self):
        """Спрашивает GitHub в отдельном потоке, чтобы окно не зависало."""
        answer = []
        worker = threading.Thread(target=lambda: answer.append(latest_build()), daemon=True)
        worker.start()

        def wait():
            if worker.is_alive():
                self.after(200, wait)
            elif answer and answer[0] > BUILD:
                self.new_build = answer[0]
                if self.stage:
                    self.update_notice(self.stage)

        self.after(200, wait)

    def update_notice(self, stage):
        self.chip(stage, 224, 8, 300, tr("Вышла сборка {} · Скачать", self.new_build),
                  self.get_update, "white")

    def get_update(self):
        messagebox.showinfo(tr("Обновление"),
                            tr("Скачайте VerstakSetup.exe. Перед установкой эта программа закроется."))
        os.startfile(RELEASE_URL)
        self.destroy()

    def send_support(self):
        def send(log):
            tools.copy_file_to_clipboard(log)
            messagebox.showinfo(tr("Внимание"),
                                tr("Лог скопирован. Вставьте его в чат (Ctrl+V) и отправьте."))
            os.startfile(SUPPORT_URL)

        self.support(send)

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
        close = rounded(head, "", 30, 30, FIELD, INK, self.destroy)
        close.config(image=icon("close", INK, 14), activebackground=FIELD, width=30, height=30)
        close.pack(side="right")
        tk.Button(head, image=icon("minimize", MUTE, 16), command=self.minimize, bg=BG, activebackground=FIELD,
                  bd=0, highlightthickness=0, cursor="hand2",
                  width=30, height=30).pack(side="right", padx=8)
        self.badge = tk.Label(head, bg=BG, fg=MUTE, font=font(9))
        self.badge.pack(side="right")
        title = text(head, "Верстак", 14, LIGHT, True, side="left")
        for widget in (head, title):
            widget.bind("<ButtonPress-1>", lambda e: Setup.grab_window(self, e))
            widget.bind("<B1-Motion>", lambda e: Setup.drag_window(self, e))
        self.side = tk.Canvas(root, width=190, height=532, bg=BG, highlightthickness=0)
        self.side.pack(side="left", anchor="n", padx=(10, 0))
        self.root_frame = root
        self.side.active = pill(186, 27, FIELD, radius=9)
        self.open(self.page)
        # Заново подгоняем размер и скругление под главное окно
        self.show()
        self.after(100, self.focus_force)

    def valid(self):
        return bool(self.game) and tools.game_exe(self.game) is not None

    def installed(self):
        return read_json(Path(self.game) / "_verstak" / "state.json") if self.valid() else {}

    def open(self, page):
        self.page = page
        old, self.stage = self.stage, None
        self.update_badge()
        pages = {"Главная": self.home, "Установленные": self.overview, "Настройки": self.settings,
                 "Профиль": self.profile,
                 "Прицел": lambda: preview.crosshair(self), "Трассеры": lambda: preview.tracers(self)}
        if page != "Главная":
            self.backdrop()
            self.top = 56
        pages.get(page, self.mods)()
        if old:
            old.destroy()

    def draw_menu(self):
        side, y = self.side, 4
        side.delete("all")
        for glyph, name in MENU:
            if not glyph:
                write(side, 14, y + 12, tr(name), 8, MUTE, True)
                y += 25 if name else 10
                continue
            self.menu_button(y, glyph, name)
            y += 27

        # Три кнопки внизу: установленные, профиль, настройки
        for x, name in ((0, "Установленные"), (64, "Профиль"), (128, "Настройки")):
            self.quick_button(x, name)
        side.create_text(93, 518, text=f"verstak  ·  v{VERSION}", fill=MUTE, font=font(8))

    def menu_button(self, y, glyph, name):
        side, tag, active = self.side, f"m{y}", name == self.page
        if not hasattr(side, "glow"):
            clear = side is self.stage
            side.glow = [pill(186, 27, mix(BG, GOLD_BG, i / 8), radius=9, bg=None if clear else BG)
                         for i in range(9)]
        if not hasattr(side, "hit"):
            side.hit = tk.PhotoImage(width=186, height=27)
        side.create_image(0, y, image=side.hit, anchor="nw", tags=tag)
        back = side.create_image(0, y, image=side.glow[8 if active else 0], anchor="nw", tags=tag)
        bar = side.create_line(4, y + 7, 4, y + 20, width=3, capstyle="round",
                               fill=GOLD if active else BG, tags=tag)
        sign = side.create_image(24, y + 13, image=icon(glyph, LIGHT), tags=tag)
        label = side.create_text(44, y + 13, text=tr(name), anchor="w",
                                 font=font(10, True), tags=tag)

        def paint(level):
            side.itemconfig(back, image=side.glow[level],
                            state="hidden" if side is self.stage and not level else "normal")
            side.itemconfig(bar, fill=mix(BG, GOLD, level / 8))
            side.itemconfig(sign, image=icon(glyph, mix(LIGHT, "#ffffff", level / 8)))
            side.itemconfig(label, fill=mix(INK, "#ffffff", level / 8))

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
        side.tag_bind(tag, "<Button-1>", lambda e: name != self.page and self.go(name))

    def quick_button(self, x, name):
        side, tag, active = self.side, f"q{x}", name == self.page
        frames = [pill(58, 34, mix(PANEL, GOLD_BG, i / 8), radius=11, bg=None if side is self.stage else BG)
                  for i in range(9)]
        side.quick = getattr(side, "quick", {})
        side.quick[name] = frames
        back = side.create_image(x, 468, image=frames[8 if active else 0], anchor="nw", tags=tag)
        glyph = {"Установленные": "check", "Профиль": "user", "Настройки": "gear"}[name]
        sign = side.create_image(x + 29, 485, image=icon(glyph, LIGHT, 20), tags=tag)

        def paint(level):
            side.itemconfig(back, image=frames[level])
            side.itemconfig(sign, image=icon(glyph, mix("#aab1c9", "#ffffff", level / 8), 20))

        self.animate_hover(tag, back, paint, name, active)

    def profiles(self):
        """Профили: {название: список модов}. Старый единственный профиль переносится."""
        config = read_json(CONFIG)
        if "profiles" in config:
            return config["profiles"]
        return {tr("Профиль {}", 1): config["profile"]} if config.get("profile") else {}

    def profile(self):
        profiles, chosen = self.profiles(), set(self.chosen())
        self.line_of_text(tr("Профили"), 18, bold=True)
        self.line_of_text(tr("Профиль с тем же названием будет перезаписан."), 9, MUTE)
        box = self.block(640, 38, 6)
        box.images.append(pill(360, 38, FIELD, radius=12, edge=EDGE, bg=None))
        box.create_image(0, 0, image=box.images[-1], anchor="nw")
        value = tk.StringVar()
        entry = tk.Entry(self.stage, textvariable=value, bg=FIELD, fg=INK, insertbackground=INK,
                         relief="flat", bd=0, highlightthickness=0, font=font(10))
        entry.value = value
        box.create_window(16, 19, window=entry, anchor="w", width=328)
        entry.bind("<Return>", lambda e: self.save_profile(value.get()))
        self.chip(box, 370, 3, 270, tr("Сохранить текущий набор"),
                  lambda: self.save_profile(value.get()), "white")
        if not profiles:
            self.line_of_text(tr("Введите название, например «Зима», и сохраните набор."), 10, MUTE)
        for name, mods in list(profiles.items())[:MAX_PROFILES]:
            row = self.block(640, 44, 3)
            active = set(mods) == chosen
            frame(row, 0, 0, 640, 44, 12, GOLD if active else EDGE)
            write(row, 16, 15, name, 10, bold=True)
            write(row, 16, 32, tr("Модов: {}", len(mods)), 9, GOLD if active else MUTE)
            self.chip(row, 428, 6, 112, tr("Применить"), lambda n=name: self.apply_profile(n))
            self.chip(row, 548, 6, 84, tr("Удалить"), lambda n=name: self.delete_profile(n), "danger")

    def save_profile(self, name):
        profiles = self.profiles()
        number = 1
        while tr("Профиль {}", number) in profiles:
            number += 1
        name = name.strip()[:24] or tr("Профиль {}", number)
        if name not in profiles and len(profiles) >= MAX_PROFILES:
            messagebox.showinfo(tr("Внимание"), tr("Профилей может быть не больше {}.", MAX_PROFILES))
            return
        self.save(profiles={**profiles, name: self.chosen()}, last_profile=name)
        self.open("Профиль")

    def apply_profile(self, name):
        self.save(chosen=self.profiles()[name], profiles=self.profiles(), last_profile=name)
        self.open(self.page)

    def delete_profile(self, name):
        if messagebox.askyesno(tr("Внимание"), tr("Удалить профиль «{}»?", name)):
            self.save(profiles={n: m for n, m in self.profiles().items() if n != name})
            self.open("Профиль")

    def saved(self, key):
        return read_json(CONFIG).get(key, {})

    def chosen(self):
        """Выбор в меню. Хранится только в config.json, игра не меняется."""
        return read_json(CONFIG).get("chosen", [])

    def go(self, page):
        self.first, self.query = 0, ""
        self.open(page)

    def button(self, value, command, width=200, block=None):
        box = (block or self.block)(width, 40, 6)
        box.images.append(pill(width, 40, ACC, bg=None))
        box.create_image(0, 0, image=box.images[-1], anchor="nw", tags="go")
        box.create_text(width / 2, 20, text=value, fill="#ffffff", font=font(10, True), tags="go")
        box.tag_bind("go", "<Button-1>", lambda e: command())
        box.tag_bind("go", "<Enter>", lambda e: box.config(cursor="hand2"))
        box.tag_bind("go", "<Leave>", lambda e: box.config(cursor=""))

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

    def destroy(self):
        if self.video:
            self.video.close()
        super().destroy()

    def load_video(self):
        """Открывает видео фона один раз на всю программу."""
        if self.video is None:
            try:
                self.video = Video(ASSETS / "bg.mp4")
            except OSError:
                self.video = False  # без фона программа работает как обычно
            else:
                self.play_video()
        return self.video

    def play_video(self):
        start = time.perf_counter()
        if self.animate and self.stage and self.state() != "iconic":
            self.video.running.set()
            self.video.show()
        else:
            self.video.running.clear()
        spent = int((time.perf_counter() - start) * 1000)
        # опрашиваем чаще, чем идут кадры, чтобы не пропускать их из-за неточности таймера
        self.after(max(1, DELAY // 2 - spent), self.play_video)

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
                                  font=font(size, True), tags=tag)

        def enter(inside):
            canvas.itemconfig(item, fill=GOLD if inside else color)
            canvas.config(cursor="hand2" if inside else "")

        canvas.tag_bind(tag, "<Enter>", lambda e: enter(True))
        canvas.tag_bind(tag, "<Leave>", lambda e: enter(False))
        canvas.tag_bind(tag, "<Button-1>", lambda e: command())

    def icon_link(self, canvas, x, y, glyph, command):
        """Кнопка окна: крупная зона нажатия и подсветка при наведении."""
        tag = f"w{x}_{y}"
        canvas.images += [tk.PhotoImage(width=36, height=32), pill(36, 32, FIELD, radius=9, bg=None)]
        back = canvas.create_image(x, y, image=canvas.images[-2], tags=tag)
        canvas.create_image(x, y, image=icon(glyph, INK, 16), tags=tag)

        def enter(inside, images=canvas.images[-2:]):
            canvas.itemconfig(back, image=images[inside])
            canvas.config(cursor="hand2" if inside else "")

        canvas.tag_bind(tag, "<Enter>", lambda e: enter(True))
        canvas.tag_bind(tag, "<Leave>", lambda e: enter(False))
        canvas.tag_bind(tag, "<Button-1>", lambda e: command())

    def backdrop(self):
        """Анимированный фон, меню и заголовок окна: общие для всех вкладок."""
        stage = tk.Canvas(self.root_frame, width=1000, height=660, bg=BG, highlightthickness=0)
        stage.images = []
        stage.place(x=0, y=0)
        # То же меню, что и на других страницах, только поверх фона
        self.stage = self.side = stage
        stage.focus_set()  # иначе горячие клавиши не доходят
        self.draw_menu()
        stage.move("all", 10, 48)
        if self.load_video():
            stage.tag_lower(stage.create_image(0, 0, image=self.video.image, anchor="nw"))

        frame(stage, 8, 46, 194, 560)
        write(stage, 14, 24, "Верстак", 14, LIGHT, True)
        stage.create_text(892, 24, text=self.badge["text"], anchor="e", fill=INK, font=font(9))
        self.icon_link(stage, 924, 24, "minimize", self.minimize)
        self.icon_link(stage, 970, 24, "close", self.destroy)
        stage.bind("<ButtonPress-1>", lambda e: setattr(stage, "drag", e.y < 48)
                   or (e.y < 48 and Setup.grab_window(self, e)))
        stage.bind("<B1-Motion>", lambda e: getattr(stage, "drag", False) and Setup.drag_window(self, e))
        if self.new_build:
            self.update_notice(stage)

        return stage

    def home(self):
        """Главная: видео на всё окно, меню и кнопки поверх неё."""
        state, ready, config = self.installed(), self.valid(), read_json(CONFIG)
        stage = self.backdrop()
        frame(stage, 220, 392, 760, 82)
        for i in range(6):
            frame(stage, 220 + i % 3 * 256, 482 + i // 3 * 60, 248, 52, 12)
        write(stage, 244, 110, "ВЕРСТАК", 9)
        write(stage, 242, 154, "ROB RUN", 38, bold=True)
        if ready:
            write(stage, 244, 200, tr("Сборка {}", tools.game_build(self.game)), 9)
            write(stage, 244, 222, tr("Изменения можно откатить."), 9)
            self.chip(stage, 244, 248, 190, tr("ИГРАТЬ"), self.launch, "white", bg=None, glyph="play")
            self.chip(stage, 244, 290, 190, tr("Вернуть всё"),
                      self.reset if state else None, bg=None, glyph="undo")
        else:
            write(stage, 244, 200, tr("Где установлена Rob Run?"), 11, bold=True)
            write(stage, 244, 224, tr("Выберите папку с ROB RUN.exe. Это нужно один раз."), 9)
            self.chip(stage, 244, 248, 190, tr("Выбрать папку"), self.choose, "white", bg=None)
            self.chip(stage, 244, 290, 190, tr("Найти через Steam"), self.find_steam, bg=None)

        used = sorted({n.split("/")[0] for n in state})
        interface = [n for n in state if n.startswith("Интерфейс/")]
        columns = (
            ("Игра", tr("Готова" if ready else "Не выбрана"),
             tr("сборка {}", tools.game_build(self.game)) if ready else "—", ready),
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
                stage.create_line(x - 12, 406, x - 12, 460, fill="#4b3076")

        icons = {name: glyph for glyph, name in MENU if glyph}
        for i, page in enumerate(("Все моды", "Одежда", "Небо и мир", "Прицел", "Интерфейс", "Оптимизация")):
            x, y, tag = 220 + i % 3 * 256, 482 + i // 3 * 60, f"tile{i}"
            # Прозрачная картинка делает кликабельной всю плитку
            area = tk.PhotoImage(width=248, height=52)
            stage.images.append(area)
            stage.create_image(x, y, image=area, anchor="nw", tags=tag)
            stage.create_image(x + 24, y + 26, image=icon(icons[page], GOLD, 20), tags=tag)
            label = stage.create_text(x + 46, y + 26, text=tr(page), anchor="w", fill=INK,
                                      font=font(10, True), tags=tag)
            stage.create_image(x + 226, y + 26, image=icon("next", MUTE, 14), tags=tag)

            def enter(inside, item=label):
                stage.itemconfig(item, fill=GOLD if inside else INK)
                stage.config(cursor="hand2" if inside else "")

            stage.tag_bind(tag, "<Enter>", lambda e, f=enter: f(True))
            stage.tag_bind(tag, "<Leave>", lambda e, f=enter: f(False))
            stage.tag_bind(tag, "<Button-1>", lambda e, n=page: self.go(n))

        write(stage, 222, 622, tr("Профили"), 9)
        self.chip(stage, 288, 606, 300, tr("Сохранить текущий набор как профиль"),
                  lambda: self.go("Профиль"), bg=None)
        last = config.get("last_profile")
        if last in self.profiles():
            self.chip(stage, 596, 606, 280, tr("Применить: {}", last),
                      lambda: self.apply_profile(last), bg=None)
        self.chip(stage, 892, 606, 86, tr("Все") + "  →", lambda: self.go("Профиль"), bg=None)

    def overview(self):
        """Страница «Установлено»: что осталось в игре от прошлых версий."""
        state = self.installed()
        self.line_of_text(tr("Установлено"), 22, bold=True)
        self.line_of_text(tr("Что сейчас в игре. Убирайте по одному — остальное останется"), 9, MUTE)
        rows = self.block(760, 450, 8)
        groups = [(c, [n for n in state if n.startswith(c + "/")]) for c in CATEGORIES]
        other = [n for n in state if n.split("/")[0] not in CATEGORIES]
        if other:
            groups.append(("Другое", other))
        half = (len(groups) + 1) // 2
        for i, (category, mods) in enumerate(groups):
            x, y = i // half * 386, i % half * 50
            frame(rows, x, y, 374, 44, 12)
            write(rows, x + 12, y + 14, tr(category), 10, bold=True)
            write(rows, x + 12, y + 31, tr("в игре") if mods else tr("не установлено"), 8,
                  GREEN if mods else MUTE)
            self.chip(rows, x + 288, y + 6, 76, tr("Убрать"),
                      (lambda m=mods: self.remove_many(m)) if mods else None, "danger")
        foot = self.block(760, 34, 6)
        write(foot, 2, 17, tr("Остались моды от прошлой версии." if state else "Игра не изменена."),
              9, GOLD if state else GREEN)
        self.chip(foot, 628, 1, 130, tr("Убрать всё"), self.reset if state else None, "danger")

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
                                   font=font(size, bold))

        for half, color in ((16, GOLD), (8, INK)):
            h = half * .866
            box.create_polygon(40 - half, 36, 40 - half / 2, 36 - h, 40 + half / 2, 36 - h, 40 + half, 36,
                               40 + half / 2, 36 + h, 40 - half / 2, 36 + h, outline=color, fill="", width=2)
        write(box, 66, 36, "ВЕРСТАК", 11, bold=True)
        write(box, 25, 108, tr("Ключ «Верстака»"), 18, bold=True)
        saved = read_json(CONFIG).get("key", "")
        name = read_json(CONFIG).get("name") or os.environ.get("USERNAME") or tr("Игрок")
        write(box, 25, 148, tr("Аккаунт: {}", name[:30]), 9)
        status = box.create_text(25, 182, anchor="w", fill=GOLD, width=410, font=font(9),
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
            box.create_text(x, y, text=tr(label), anchor=anchor, fill=GOLD, font=font(9), tags=tag)
            box.tag_bind(tag, "<Button-1>", lambda e, c=command: c())
            box.tag_bind(tag, "<Enter>", lambda e: box.config(cursor="hand2"))
            box.tag_bind(tag, "<Leave>", lambda e: box.config(cursor=""))
        self.chip(box, 20, 468, 240, tr("Вернуть игру в оригинал"),
                  restore if self.installed() else None, "danger", bg=BG, glyph="undo")
        center(536, f"v{VERSION}", 8, MUTE)
        close_button = rounded(box, "", 30, 30, FIELD, INK, done)
        close_button.config(image=icon("close", INK, 14), activebackground=FIELD, width=30, height=30)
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

    def block(self, w, h, gap=4, x=224):
        """Следующий блок страницы, прямо поверх фона."""
        layer = Layer(self.stage, x, self.top + gap)
        self.top += h + 2 * gap
        return layer

    def line_of_text(self, value, size=11, color=INK, bold=False):
        write(self.block(760, int(size * 1.7), 2), 0, size * .85, value, size, color, bold)

    def panel(self, parent, w, h, title, x=224):
        box = Layer(self.stage, x, self.top)
        frame(box, 0, 0, w, h)
        if title:
            write(box, 18, 25, tr(title), 11, bold=True)
        return box

    def chip(self, box, x, y, w, label, command, kind="line", bg=PANEL, glyph=None):
        """Кнопка-капсула: white — белая, line — контурная, danger — красная."""
        if isinstance(box, Layer) or box is self.stage:
            bg = None
        fill, edge, ink, lit = {
            "white": ("#ececee", None, "#140d20", "#ffffff"),
            "line": ("#1d122d", "#372356", INK, "#2b1b43"),
            "danger": ("#1d122d", "#3d2229", "#ff9aa8", "#241738"),
        }[kind]
        if command is None:
            ink, edge = "#6b45a9", "#2b1c44"
        normal = pill(w, 32, fill, bg=bg, edge=edge)
        hover = pill(w, 32, lit, bg=bg, edge=GOLD if kind == "line" else edge)
        box.images += [normal, hover]
        tag = f"b{x}_{y}"
        back = box.create_image(x, y, image=normal, anchor="nw", tags=tag)
        item = box.create_text(x + w / 2 + (11 if glyph else 0), y + 16, text=label, fill=ink,
                               font=font(9, True), tags=tag)
        if glyph:
            left = box.bbox(item)[0]
            box.create_image(left - 14, y + 16, image=icon(glyph, ink, 15), tags=tag)
        if command is None:
            return

        def enter(inside):
            box.itemconfig(back, image=hover if inside else normal)
            box.config(cursor="hand2" if inside else "")

        box.tag_bind(tag, "<Enter>", lambda e: enter(True))
        box.tag_bind(tag, "<Leave>", lambda e: enter(False))
        box.tag_bind(tag, "<Button-1>", lambda e: command())

    def toggle(self, box, x, y, on, command):
        box.images += [pill(40, 22, GOLD if on else "#3f2964", 29 if on else 11, bg=None if isinstance(box, Layer) else PANEL,
                            knob_color="#170f24" if on else "#ffffff")]
        tag = f"t{x}_{y}"
        box.create_image(x, y, image=box.images[-1], anchor="nw", tags=tag)
        box.tag_bind(tag, "<Button-1>", lambda e: command(not on))
        box.tag_bind(tag, "<Enter>", lambda e: box.config(cursor="hand2"))
        box.tag_bind(tag, "<Leave>", lambda e: box.config(cursor=""))

    def set_option(self, **values):
        self.save(**values)
        self.animate = read_json(CONFIG).get("animation", True)
        tools.set_language(read_json(CONFIG).get("language", "auto"))
        self.open("Настройки")

    def settings(self):
        config, state, ready = read_json(CONFIG), self.installed(), self.valid()
        self.line_of_text(tr("Настройки"), 22, bold=True)
        self.line_of_text(tr("Управление программой и файлами игры"), 9, MUTE)
        self.top += 8
        account = self.panel(None, 440, 150, "Аккаунт")
        write(account, 18, 60, (config.get("name") or os.environ.get("USERNAME") or tr("Игрок"))[:32],
              10, bold=True)
        write(account, 18, 80, tr("Ключ: {} · модов установлено: {}",
                               "…" + config["key"][-5:] if config.get("key") else tr("не введён"), len(state)), 9, MUTE)
        self.chip(account, 18, 102, 130, tr("Изменить ключ"), self.key_window, "white")
        self.chip(account, 156, 102, 100, tr("Профиль"), lambda: self.go("Профиль"))

        app = self.panel(None, 310, 150, "Программа", x=674)
        self.top += 158
        chosen = config.get("language", "auto")
        shown = "Русский" if tools.language == "ru" else "English"
        write(app, 18, 52, f"{tr('Язык')} · {shown}", 9, MUTE)
        app.images += [pill(280, 34, "#120c1c", bg=None, edge=EDGE),
                       pill(90, 28, "#342858", bg=None, edge="#5b4a8c")]
        app.create_image(15, 66, image=app.images[-2], anchor="nw")
        for i, (value, label) in enumerate((("auto", "Windows"), ("ru", "Русский"), ("en", "English"))):
            x, tag = 18 + i * 92, f"lang_{value}"
            app.images.append(tk.PhotoImage(width=90, height=28))
            app.create_image(x, 69, image=app.images[-1], anchor="nw", tags=tag)
            if value == chosen:
                app.create_image(x, 69, image=app.images[-1], anchor="nw", tags=tag)
            app.create_text(x + 45, 83, text=label, fill=INK if value == chosen else MUTE,
                            font=font(9, True), tags=tag)
            app.tag_bind(tag, "<Button-1>", lambda e, v=value: self.set_option(language=v))
            app.tag_bind(tag, "<Enter>", lambda e: app.config(cursor="hand2"))
            app.tag_bind(tag, "<Leave>", lambda e: app.config(cursor=""))
        write(app, 18, 124, tr("Анимация гифки"), 10, bold=True)
        self.toggle(app, 252, 113, self.animate, lambda on: self.set_option(animation=on))

        folder = self.panel(None, 760, 86, "Папка игры")
        self.top += 94
        self.chip(folder, 404, 10, 156, tr("Выбрать папку…"), self.choose)
        self.chip(folder, 568, 10, 174, tr("Найти через Steam"), self.find_steam)
        path = self.game if len(self.game) <= 84 else "…" + self.game[-83:]
        folder.create_text(18, 54, text=path or tr("Не выбрана"), anchor="w", fill=MUTE,
                           font=("Consolas" if path else "Segoe UI", 9))

        back = self.panel(None, 760, 104, "Вернуть как было")
        self.top += 112
        write(back, 18, 49, tr("Моды применены. Откат вернёт оригинальные файлы."
                              if state else "Моды не установлены."), 9, MUTE)
        foreign = tools.foreign_files(self.game, state) if ready else []
        self.chip(back, 18, 62, 160, tr("Вернуть оригинал"), self.reset if state else None, "danger")
        self.chip(back, 186, 62, 180, tr("Убрать чужие файлы"), self.clean if foreign else None)
        self.chip(back, 662, 62, 80, tr("Копии"), self.open_backups if ready else None)

        support = self.panel(None, 760, 104, "Файл для поддержки")
        self.top += 112
        write(support, 18, 49, tr("Скопируйте verstak.log и вставьте в чат поддержки."), 9, MUTE)
        self.chip(support, 18, 62, 160, tr("Скопировать файл"),
                  lambda: self.support(tools.copy_file_to_clipboard), "white")
        self.chip(support, 186, 62, 180, tr("Показать в папке"),
                  lambda: self.support(tools.show_in_folder))
        self.chip(support, 374, 62, 210, tr("Отправить в поддержку"), self.send_support, "white")

        self.line_of_text(f"ВЕРСТАК v{VERSION}  /  ROB RUN {tools.game_build(self.game)}  /  "
                          + tr("Горячие клавиши: Ctrl+F — поиск, Esc — на главную"), 9, MUTE)

    def find_steam(self):
        path = tools.find_steam_game()
        if path:
            self.use_game(path)
        else:
            messagebox.showinfo(tr("Внимание"), tr("Игра не найдена в библиотеках Steam."))

    def clean(self):
        files = tools.foreign_files(self.game, self.installed())
        shown = "\n".join(p.relative_to(self.game).as_posix() for p in files[:12])
        if len(files) > 12:
            shown += f"\n… +{len(files) - 12}"
        if messagebox.askyesno(tr("Внимание"), tr("Убрать эти файлы? Они будут перенесены в _verstak\\removed:\n\n{}", shown)):
            self.run(lambda: tools.move_away(self.game, files))

    def open_backups(self):
        def show():
            folder = Path(self.game) / "_verstak" / "backup"
            folder.mkdir(parents=True, exist_ok=True)
            os.startfile(folder)

        self.run(show)

    def support(self, action):
        tools.log(LOG, f"version {VERSION}; game {self.game}; build {tools.game_build(self.game)}; "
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
        names = sorted(n for n in found if self.page == "Все моды" or n.startswith(self.page + "/"))
        self.line_of_text(tr(self.page), 18, bold=True)
        self.line_of_text(tr("Только меню: в игре ничего не меняется."), 9, MUTE)
        if not names:
            self.search_field(lambda: None)  # поле видно и в пустом разделе
            self.line_of_text(tr("Здесь пока пусто. Добавьте папку с модом."), 11, MUTE)
            self.button(tr("Открыть папку модов"), lambda: os.startfile(here), 220)
            self.button(tr("Обновить список"), lambda: self.open(self.page), 220)
            if self.installed():
                self.button(tr("Вернуть всё"), self.reset, 140)
            return
        favorites = set(read_json(CONFIG).get("favorites", []))
        names.sort(key=lambda n: n not in favorites)
        layers = []

        def block(*size):
            layers.append(self.block(*size))
            return layers[-1]

        def button(*args):
            self.button(*args, block=block)

        def show():
            for layer in layers:
                layer.delete("all")
            layers.clear()
            self.top = list_top
            query = self.query.strip().casefold()
            shown = [n for n in names if query in n.split("/")[-1].casefold() and (not self.only or n in state)]
            self.first = self.first if self.first < len(shown) else 0
            if not shown:
                write(block(540, 24, 6), 0, 12, tr("Ничего не найдено."), 11, MUTE)
            for name in shown[self.first:self.first + 5 - (len(shown) > 5)]:
                self.mod_card(block(640, 60, 3), name, name in state, name in favorites)
            if len(shown) > 5:
                write(block(540, 16, 2), 0, 8, f"{self.first + 1}–{min(self.first + 4, len(shown))} / {len(shown)}", 9, MUTE)
                button(tr("Ещё моды"), self.more, 140)
            if self.installed():
                button(tr("Вернуть всё"), self.reset, 140)

        self.search_field(show)
        list_top = self.top
        show()

    def mod_card(self, card, name, on, favorite):
        folder = LIBRARY / name
        frame(card, 0, 0, 640, 60, color=GOLD if on else EDGE)
        hit_tag = f"row{card.prefix}"
        card.images.append(tk.PhotoImage(width=516, height=60))
        card.create_image(0, 0, image=card.images[-1], anchor="nw", tags=hit_tag)
        picture = mod_picture(folder)
        if picture:
            card.images.append(picture)
            card.create_image(8, 8, image=picture, anchor="nw", tags=hit_tag)
        else:
            card.images.append(pill(72, 44, FIELD, radius=10, bg=None))
            card.create_image(8, 8, image=card.images[-1], anchor="nw", tags=hit_tag)
            glyphs = {title: glyph for glyph, title in MENU if glyph}
            card.create_image(44, 30, image=icon(glyphs.get(name.split("/")[0], "grid"), MUTE, 20),
                              tags=hit_tag)
        about = mod_info(folder)
        card.create_text(94, 20 if about else 30, text=name.split("/")[-1][:44], anchor="w", fill=INK,
                         font=font(11, True), tags=hit_tag)
        if about:
            card.create_text(94, 42, text=about, anchor="w", fill=MUTE, font=font(9), tags=hit_tag)
        card.tag_bind(hit_tag, "<Button-1>", lambda e: self.switch(name, on))
        card.tag_bind(hit_tag, "<Enter>", lambda e: card.config(cursor="hand2"))
        card.tag_bind(hit_tag, "<Leave>", lambda e: card.config(cursor=""))
        star = f"star{card.prefix}"
        card.images.append(tk.PhotoImage(width=36, height=36))
        card.create_image(540, 30, image=card.images[-1], tags=star)
        card.create_image(540, 30, image=icon("star", GOLD if favorite else MUTE, 20, favorite), tags=star)
        card.tag_bind(star, "<Button-1>", lambda e: self.favorite(name))
        card.tag_bind(star, "<Enter>", lambda e: card.config(cursor="hand2"))
        card.tag_bind(star, "<Leave>", lambda e: card.config(cursor=""))
        self.toggle(card, 578, 19, on, lambda value: self.switch(name, on))

    def favorite(self, name):
        favorites = set(read_json(CONFIG).get("favorites", []))
        self.save(favorites=sorted(favorites ^ {name}))
        self.open(self.page)

    def find_key(self, event):
        # по коду клавиши, чтобы Ctrl+F работал и в русской раскладке
        if (event.keycode == 70 or event.keysym.lower() == "f") and self.stage:
            if not (self.search and self.search.winfo_exists()):
                self.go("Все моды")
            if self.search and self.search.winfo_exists():
                self.search.focus_set()
            return "break"

    def toggle_only(self):
        self.only, self.first = not self.only, 0
        self.open(self.page)

    def search_field(self, changed):
        """Поле поиска: список обновляется по мере ввода, Esc очищает."""
        box = self.block(540, 38, 4)
        box.images.append(pill(360, 38, FIELD, radius=12, edge=EDGE, bg=None))
        box.create_image(0, 0, image=box.images[-1], anchor="nw")
        box.create_image(20, 19, image=icon("search", MUTE, 16))
        value = tk.StringVar(value=self.query)
        entry = tk.Entry(self.stage, textvariable=value, bg=FIELD, fg=INK, insertbackground=INK,
                         relief="flat", bd=0, highlightthickness=0, font=font(10))
        box.create_window(38, 19, window=entry, anchor="w", width=306)
        self.chip(box, 370, 3, 170, tr("Только выбранные"), self.toggle_only,
                  "white" if self.only else "line")
        hint = tk.Label(entry, text=tr("Поиск по названию (Ctrl+F)"), bg=FIELD, fg=MUTE, bd=0, padx=0,
                        font=font(10), cursor="xterm")
        hint.bind("<Button-1>", lambda e: entry.focus_set())

        def update(*_):
            if value.get():
                hint.place_forget()
            else:
                hint.place(x=2, rely=.5, anchor="w")
            if value.get() != self.query:
                self.query, self.first = value.get(), 0
                changed()

        value.trace_add("write", update)
        # первый Esc очищает поиск, второй ведёт на главную
        entry.bind("<Escape>", lambda e: (value.set(""), "break")[1] if value.get() else None)
        entry.value = value  # переменная должна жить, пока живо поле
        self.search = entry
        update()

    def more(self):
        self.first += 4
        self.open(self.page)

    def run(self, action):
        try:
            if action():
                messagebox.showwarning(tr("Внимание"), tr("Часть файлов изменилась или пропала. Проверьте целостность игры в её лаунчере."))
        except (OSError, ValueError) as error:
            tools.log(LOG, f"error: {error}")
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
        if not tools.game_exe(path):
            messagebox.showerror(tr("Не та папка"), tr("Здесь нет ROB RUN.exe."))
            return
        self.use_game(path)

    def use_game(self, path):
        if path != self.game:
            self.save(game=path, signature=tools.signature(path))
        self.game = path
        tools.log(LOG, f"game folder: {path}")
        self.open(self.page)


if __name__ == "__main__":
    App().mainloop()
