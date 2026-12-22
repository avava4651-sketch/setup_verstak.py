"""Установщик программы «Верстак»."""
import functools, os, subprocess, sys, threading, tkinter as tk, urllib.request
from pathlib import Path
from tkinter import filedialog, messagebox

BG, INK, MUTE, ACC = "#0b0b0c", "#ececee", "#8e8e93", "#2c2c31"
FIELD, LIGHT = "#1b1b1e", "#d1b47a"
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
        self.label("Моды для Rob Run с откатом изменений · сборка 4", 10, MUTE)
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
