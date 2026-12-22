"""Предпросмотр прицела и трассеров. Рисует только в окне «Верстака», игру не читает и не меняет."""
import tkinter as tk

from setup_verstak import BG, FIELD, INK, LIGHT, MUTE
from tools import tr

PANEL, EDGE = "#141416", "#27272b"
COLORS = ("#ffffff", "#3cff14", "#00e5ff", "#ff2bd1", "#ffe600", "#ff3b3b", "#d1b47a")
SHAPES = ("Крест", "Т-образный", "Косой крест", "Точка", "Круг", "Квадрат", "Ромб")
DEFAULT = {"shape": "Крест", "color": "#ffffff", "size": 6, "width": 2, "gap": 3, "dot": 0}


def heading(app, title):
    for value, size, color in ((tr(title), 18, INK), (tr("Только предпросмотр: в игре ничего не меняется."), 9, MUTE)):
        tk.Label(app.body, text=value, bg=BG, fg=color, font=("Segoe UI", size, "bold")).pack(anchor="w")


def draw(canvas, cx, cy, data, zoom):
    s, w, g, c = data["size"] * zoom, data["width"] * zoom, data["gap"] * zoom, data["color"]
    r, shape = g + s, data["shape"]

    def line(x1, y1, x2, y2):
        canvas.create_line(cx + x1, cy + y1, cx + x2, cy + y2, fill=c, width=w, tags="aim")

    if shape in ("Крест", "Т-образный"):
        line(-r, 0, -g, 0)
        line(g, 0, r, 0)
        line(0, g, 0, r)
        if shape == "Крест":
            line(0, -r, 0, -g)
    elif shape == "Косой крест":
        for x, y in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            line(x * g, y * g, x * r, y * r)
    elif shape == "Круг":
        canvas.create_oval(cx - r, cy - r, cx + r, cy + r, outline=c, width=w, tags="aim")
    elif shape == "Квадрат":
        canvas.create_rectangle(cx - r, cy - r, cx + r, cy + r, outline=c, width=w, tags="aim")
    elif shape == "Ромб":
        canvas.create_polygon(cx, cy - r, cx + r, cy, cx, cy + r, cx - r, cy, fill="", outline=c,
                              width=w, tags="aim")
    dot = max(data["dot"], 2 if shape == "Точка" else 0) * zoom
    if dot:
        canvas.create_oval(cx - dot, cy - dot, cx + dot, cy + dot, fill=c, outline="", tags="aim")


def swatches(app, parent, current, pick):
    row = tk.Frame(parent, bg=BG)
    row.pack(anchor="w", pady=6)
    for color in COLORS:
        tk.Button(row, bg=color, activebackground=color, width=3, bd=0, relief="flat", cursor="hand2",
                  highlightthickness=2, highlightbackground=LIGHT if color == current else EDGE,
                  command=lambda c=color: pick(c)).pack(side="left", padx=(0, 8))


def crosshair(app):
    data = {**DEFAULT, **app.saved("crosshair")}
    heading(app, "Прицел")
    view = tk.Canvas(app.body, width=760, height=190, bg="#0f0f11", highlightthickness=1,
                     highlightbackground=EDGE)
    view.pack(anchor="w", pady=8)

    def redraw():
        view.delete("all")
        view.create_rectangle(640, 16, 744, 120, fill=PANEL, outline=EDGE)
        view.create_text(692, 134, text=tr("ЛУПА ×4"), fill=MUTE, font=("Segoe UI", 8))
        draw(view, 380, 95, data, 1)
        draw(view, 692, 68, data, 4 if data["size"] + data["gap"] <= 12 else 2)

    def change(**values):
        data.update(values)
        app.save(crosshair=data)
        redraw()

    def pick(**values):
        app.save(crosshair={**data, **values})
        app.open("Прицел")

    shapes = tk.Frame(app.body, bg=BG)
    shapes.pack(anchor="w")
    for name in SHAPES:
        on = name == data["shape"]
        tk.Button(shapes, text=tr(name), bg=FIELD if on else PANEL, fg=LIGHT if on else INK,
                  activebackground=FIELD, activeforeground=LIGHT, bd=0, relief="flat", cursor="hand2",
                  padx=10, pady=6, font=("Segoe UI", 9, "bold"),
                  command=lambda n=name: pick(shape=n)).pack(side="left", padx=(0, 6))
    swatches(app, app.body, data["color"], lambda c: pick(color=c))
    for key, label, low, high in (("size", "Размер", 1, 20), ("width", "Толщина", 1, 6),
                                  ("gap", "Зазор", 0, 15), ("dot", "Точка в центре", 0, 5)):
        row = tk.Frame(app.body, bg=BG)
        row.pack(anchor="w")
        tk.Label(row, text=tr(label), bg=BG, fg=INK, width=16, anchor="w",
                 font=("Segoe UI", 10, "bold")).pack(side="left", anchor="s")
        scale = tk.Scale(row, from_=low, to=high, orient="horizontal", length=560, bg=BG, fg=MUTE,
                         troughcolor=FIELD, activebackground=LIGHT, highlightthickness=0, bd=0,
                         sliderrelief="flat")
        scale.set(data[key])
        scale.config(command=lambda v, k=key: change(**{k: int(float(v))}))
        scale.pack(side="left")
    redraw()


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
