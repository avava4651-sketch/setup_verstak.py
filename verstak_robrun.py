"""Верстак: установщик модов для Rob Run.

Моды лежат в папке "mods_library" рядом с программой:
mods_library/Название мода/...файлы так же, как в папке игры...
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

import tools
from tools import tr
from setup_verstak import ACC, BG, FIELD, INK, LIGHT, MUTE, Setup, mix, pill, rounded

APP = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
LIBRARY = APP / "mods_library"
CONFIG = APP / "config.json"
LOG = APP / "verstak.log"
VERSION = "1.2"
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


def install(game, mod, name=None):
    name = name or mod.name
    store = game / "_verstak"
    store.mkdir(exist_ok=True)
    state = read_json(store / "state.json")
    if name in state:
        raise ValueError(tr("Этот мод уже установлен."))
    files = [p for p in mod.rglob("*") if p.is_file()]
    if not files:
        raise ValueError(tr("В папке мода нет файлов."))
    taken = {name.lower() for items in state.values() for name in items}
    clash = [p for p in files if p.relative_to(mod).as_posix().lower() in taken]
    if clash:
        raise ValueError(tr("Файл {} уже занят другим модом.", clash[0].name))
    state[name] = {}
    for src in files:
        rel = src.relative_to(mod).as_posix()
        dst = game / rel
        backed_up = dst.exists()
        if backed_up:
            safe_copy(dst, store / "backup" / rel)
        state[name][rel] = {"hash": digest(src), "backup": backed_up}
        write_json(store / "state.json", state)
        safe_copy(src, dst)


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


def refresh(game, library):
    """После обновления игры ставит включённые моды заново. Возвращает неудачные."""
    store = game / "_verstak"
    state = read_json(store / "state.json")
    failed = []
    for name, files in state.items():
        for rel, info in files.items():
            src, dst, backup = library / name / rel, game / rel, store / "backup" / rel
            try:
                wanted = digest(src)
                current = digest(dst) if dst.exists() else None
                if current not in (wanted, info["hash"]):
                    # Сейчас здесь новый оригинал из обновления: сохраняем его
                    info["backup"] = current is not None
                    if current is not None:
                        safe_copy(dst, backup)
                info["hash"] = wanted
                write_json(store / "state.json", state)
                if current != wanted:
                    safe_copy(src, dst)
            except OSError:
                failed.append(f"{name}: {rel}")
    return failed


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
        tools.set_language(config.get("language", "auto"))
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
        self.after(300, self.check_update)

    def check_update(self):
        if not self.valid():
            return
        config, now = read_json(CONFIG), tools.signature(self.game)
        before = config.get("signature")
        if before == now:
            return
        if before and self.installed():
            if not config.get("reinstall", True):
                return
            try:
                failed = refresh(Path(self.game), LIBRARY)
            except (OSError, ValueError) as error:
                failed = [str(error)]
            tools.log(LOG, f"game updated, reinstall failed: {failed}")
            if failed:
                messagebox.showwarning(tr("Внимание"), tr("Не удалось восстановить: {}", "\n".join(failed[:10])))
                return
        write_json(CONFIG, {**read_json(CONFIG), "signature": now})
        self.open(self.page)

    def valid(self):
        return bool(self.game) and tools.game_exe(self.game) is not None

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
                 "Профиль": self.profile}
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

    def save_profile(self):
        if not self.valid():
            return self.open("Главная")
        write_json(CONFIG, {**read_json(CONFIG), "profile": list(self.installed())})
        self.open("Профиль")

    def apply_profile(self):
        if not self.valid():
            return self.open("Главная")
        game, saved = Path(self.game), read_json(CONFIG).get("profile", [])

        def apply():
            skipped = sum(remove(game, n) for n in list(self.installed()) if n not in saved)
            for name in saved:
                if name not in self.installed():
                    if not (LIBRARY / name).is_dir():
                        raise ValueError(tr("Нет папки мода: {}", name))
                    install(game, LIBRARY / name, name)
            return skipped

        self.run(apply)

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

    def pending(self):
        """Есть ли включённые моды, которые нужно поставить заново."""
        state = self.installed()
        if not state:
            return False
        if read_json(CONFIG).get("signature") != tools.signature(self.game):
            return True
        return any(not (Path(self.game) / rel).exists() for files in state.values() for rel in files)

    def apply_pending(self):
        def apply():
            failed = refresh(Path(self.game), LIBRARY)
            if failed:
                raise ValueError(tr("Не удалось восстановить: {}", "\n".join(failed[:10])))
            self.save(signature=tools.signature(self.game))

        self.run(apply)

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
            write(stage, 244, 200, tr("Сборка {}", tools.game_build(self.game)), 9)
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
        pending = ready and self.pending()
        interface = [n for n in state if n.startswith("Интерфейс/")]
        columns = (
            ("Игра", tr("Готова" if ready else "Не выбрана"),
             tr("сборка {}", tools.game_build(self.game)) if ready else "—", ready),
            ("Моды", tr("В игре: {}", len(state)), ", ".join(tr(n) for n in used) or "—", bool(state)),
            ("Изменения", tr("Нужно применить" if pending else "Всё применено" if state else "Оригинал"),
             tr("выбор уже в игре" if state and not pending else "откройте «Установленные»" if pending
                else "файлы не менялись"), ready and not pending),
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
                  self.save_profile if ready else None, bg=None)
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

        pending = ready and self.pending()
        foot = tk.Canvas(self.body, width=760, height=34, bg=BG, highlightthickness=0)
        foot.images = []
        foot.pack(anchor="w", pady=(10, 0))
        message = ("Нужно применить: игра обновилась или пропали файлы." if pending
                   else "✓ Всё выбранное уже в игре. Можно запускать Rob Run." if state
                   else "Моды не установлены.")
        write(foot, 2, 17, tr(message), 9, GOLD if pending else GREEN if state else MUTE)
        self.chip(foot, 488, 1, 130, tr("Убрать всё"), self.reset if state else None, "danger", bg=BG)
        self.chip(foot, 628, 1, 130, "✓  " + tr("Применить"),
                  self.apply_pending if pending else None, "white" if pending else "line", bg=BG)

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
        tools.set_language(read_json(CONFIG).get("language", "auto"))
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
        shown = "Русский" if tools.language == "ru" else "English"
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
        write(folder, 30, 80, tr("После обновления игры"), 10, bold=True)
        write(folder, 30, 100, tr("Автоматически установить выбранные моды заново"), 8, MUTE)
        self.toggle(folder, 702, 80, config.get("reinstall", True),
                    lambda on: self.set_option(reinstall=on))

        back = self.panel(self.body, 760, 104, "Вернуть как было")
        back.pack(anchor="w", pady=(8, 0))
        write(back, 18, 49, tr("Моды применены. Откат вернёт оригинальные файлы."
                              if state else "Моды не установлены."), 9, MUTE)
        foreign = tools.foreign_files(self.game, state) if ready else []
        self.chip(back, 18, 62, 160, tr("Вернуть оригинал"), self.reset if state else None, "danger")
        self.chip(back, 186, 62, 180, tr("Убрать чужие файлы"), self.clean if foreign else None)
        self.chip(back, 662, 62, 80, tr("Копии"), self.open_backups if ready else None)

        support = self.panel(self.body, 760, 104, "Файл для поддержки")
        support.pack(anchor="w", pady=(8, 0))
        write(support, 18, 49, tr("Скопируйте verstak.log и вставьте в чат поддержки."), 9, MUTE)
        self.chip(support, 18, 62, 160, tr("Скопировать файл"),
                  lambda: self.support(tools.copy_file_to_clipboard), "white")
        self.chip(support, 186, 62, 180, tr("Показать в папке"),
                  lambda: self.support(tools.show_in_folder))

        tk.Label(self.body, text=f"ВЕРСТАК   v{VERSION}     /     ROB RUN   {tools.game_build(self.game)}",
                 bg=BG, fg=MUTE, font=("Consolas", 8)).pack(anchor="w", pady=(8, 0))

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
        state = self.installed()
        found = set(state)
        for folder in (p for p in LIBRARY.iterdir() if p.is_dir()):
            if folder.name in CATEGORIES:
                found |= {f"{folder.name}/{m.name}" for m in folder.iterdir() if m.is_dir()}
            else:
                found.add(folder.name)
        here = LIBRARY / self.page if self.page in CATEGORIES else LIBRARY
        names = sorted(n for n in found
                       if self.page == "Все моды" or (self.page == "Установленные" and n in state) or n.startswith(self.page + "/"))
        text(self.body, tr(self.page), 18, bold=True)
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
        if state:
            self.button(tr("Вернуть всё"), self.reset, 140)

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
        if not self.valid():
            return self.open("Главная")
        game = Path(self.game)
        self.run(lambda: remove(game, name) if on else install(game, LIBRARY / name, name))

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
