"""Установщик программы «Верстак»."""
import functools, os, subprocess, sys, threading, tkinter as tk, urllib.request
from pathlib import Path
from tkinter import filedialog, messagebox

from ui import font, icon

BG, INK, MUTE, ACC = "#0d0915", "#f1eff6", "#aba6ba", "#4c3687"
FIELD, LIGHT = "#1f1430", "#a98bff"
EDGE, HOVER = "#33224f", "#5e45a3"
W = 460  # ширина содержимого окна
PAYLOAD = Path(getattr(sys, "_MEIPASS", Path(__file__).parent)) / "Verstak.exe"
# Прямая ссылка https на Verstak.exe. Если пусто, программа берётся из самого установщика.
DOWNLOAD_URL = ""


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
        bg = "#170f24"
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
                  font=font(11, True), command=command)
    b.image = img
    return b


class Setup(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Установка «Верстака»")
        self.configure(bg=BG, padx=28, pady=22)
        self.resizable(False, False)
        self.after(10, self.round_window)
        self.path = tk.StringVar(value=str(Path(os.environ["LOCALAPPDATA"]) / "Programs" / "Verstak"))
        self.link, self.start = tk.BooleanVar(value=True), tk.BooleanVar(value=True)
        self.header()
        self.folder_field()
        self.options()
        self.bar = tk.Canvas(self, width=W, height=28, bg=BG, highlightthickness=0)
        self.bar.create_text(2, 9, text="Готов к установке", anchor="w", fill=MUTE,
                             font=font(9), tags="status")
        self.bar.create_text(W - 2, 9, text="0%", anchor="e", fill=LIGHT,
                             font=font(9, True), tags="percent")
        self.bar.create_line(3, 22, W - 3, 22, width=4, capstyle="round", fill=FIELD)
        self.bar.pack(pady=(14, 10))
        self.button = rounded(self, "Установить", W, 42, ACC, "#ffffff", self.install)
        self.button.config(padx=0, pady=0)  # иначе кнопка шире остальных блоков
        self.button.pack()
        hover = pill(W, 42, HOVER)
        self.button.bind("<Enter>", lambda e: self.button.config(image=hover))
        self.button.bind("<Leave>", lambda e: self.button.config(image=self.button.image))

    def header(self):
        """Значок, название и крестик. За шапку окно можно перетаскивать."""
        head = tk.Canvas(self, width=W, height=48, bg=BG, highlightthickness=0)
        head.pack()
        for r, color, width in ((21, LIGHT, 4), (10, INK, 3)):
            h = r * .866
            head.create_polygon(24 - r, 24, 24 - r / 2, 24 - h, 24 + r / 2, 24 - h, 24 + r, 24,
                                24 + r / 2, 24 + h, 24 - r / 2, 24 + h,
                                outline=color, fill="", width=width)
        head.create_text(58, 14, text="Верстак", anchor="w", fill=INK, font=font(17, True))
        head.create_text(60, 37, text="Меню оформления · версия 2.4", anchor="w", fill=MUTE,
                         font=font(9))
        close = rounded(head, "", 30, 30, FIELD, INK, self.destroy)
        close.config(image=icon("close", INK, 14), bg=BG, activebackground=FIELD, width=30, height=30)
        head.create_window(W, 0, window=close, anchor="ne")
        head.bind("<ButtonPress-1>", self.grab_window)
        head.bind("<B1-Motion>", self.drag_window)

    def folder_field(self):
        tk.Label(self, text="ПАПКА УСТАНОВКИ", bg=BG, fg=MUTE,
                 font=font(8, True)).pack(anchor="w", pady=(18, 4))
        field = tk.Canvas(self, width=W, height=36, bg=BG, highlightthickness=0)
        field.image = pill(W, 36, FIELD, radius=12, edge=EDGE)
        field.create_image(0, 0, image=field.image, anchor="nw")
        entry = tk.Entry(field, textvariable=self.path, relief="flat", bd=0, highlightthickness=0,
                         bg=FIELD, fg=INK, insertbackground=INK, font=font(10))
        field.create_window(14, 18, window=entry, anchor="w", width=W - 120)
        normal, lit = pill(88, 26, ACC, bg=FIELD), pill(88, 26, HOVER, bg=FIELD)
        change = tk.Button(field, text="Изменить", image=normal, compound="center", fg="#ffffff",
                           activeforeground="#ffffff", bg=FIELD, activebackground=FIELD, bd=0,
                           relief="flat", cursor="hand2", highlightthickness=0,
                           font=font(9, True), padx=0, pady=0, command=self.choose)
        change.bind("<Enter>", lambda e: change.config(image=lit))
        change.bind("<Leave>", lambda e: change.config(image=normal))
        field.create_window(W - 6, 18, window=change, anchor="e")
        field.pack()

    def options(self):
        """Два переключателя в одной карточке."""
        box = tk.Canvas(self, width=W, height=96, bg=BG, highlightthickness=0)
        box.image = pill(W, 96, FIELD, radius=14, edge=EDGE)
        box.create_image(0, 0, image=box.image, anchor="nw")
        box.create_line(16, 48, W - 16, 48, fill=EDGE)
        self.toggle(box, 24, "Ярлык на рабочем столе и в меню «Пуск»", self.link)
        self.toggle(box, 72, "Запустить после установки", self.start)
        box.pack(pady=(12, 0))

    def toggle(self, box, y, title, var):
        box.create_text(16, y, text=title, anchor="w", fill=INK, font=font(10))
        frames = []
        for i in range(13):
            t = i / 12
            t = t * t * (3 - 2 * t)  # мягкий разгон и торможение
            frames.append(pill(44, 24, mix("#3a2a5c", LIGHT, t), 12 + 20 * t, bg=FIELD))
        pos = 12 if var.get() else 0
        switch = tk.Button(box, image=frames[pos], bg=FIELD, activebackground=FIELD,
                           bd=0, relief="flat", cursor="hand2", highlightthickness=0)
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
        box.create_window(W - 14, y, window=switch, anchor="e")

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

    def choose(self):
        folder = filedialog.askdirectory()
        if folder:
            self.path.set(str(Path(folder) / "Verstak"))

    def step(self, value, status="Установка…"):
        self.bar.itemconfig("status", text="Готово" if value == 100 else status)
        self.bar.itemconfig("percent", text=f"{value}%")
        self.bar.delete("fill")
        if value:
            self.bar.create_line(3, 22, 3 + (W - 6) * value / 100, 22, width=4,
                                 capstyle="round", fill=LIGHT, tags="fill")
        self.update_idletasks()

    def get_app(self, exe):
        """Получает программу в отдельном потоке, чтобы окно не зависало."""
        if DOWNLOAD_URL and not DOWNLOAD_URL.lower().startswith("https://"):
            raise OSError("Ссылка на программу должна начинаться с https://")
        source = DOWNLOAD_URL or PAYLOAD
        verb = "Скачивание" if DOWNLOAD_URL else "Копирование"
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
        if not DOWNLOAD_URL and not PAYLOAD.exists():
            messagebox.showerror("Это не готовый установщик",
                                 "Скачайте VerstakSetup.exe из раздела Releases на GitHub.")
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


if __name__ == "__main__":
    Setup().mainloop()
