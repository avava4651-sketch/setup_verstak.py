"""Предпросмотр прицела и трассеров. Рисует только в окне «Верстака», игру не читает и не меняет."""
import tkinter as tk

from setup_verstak import BG, INK, MUTE, mix, pill
from layer import Layer
from tools import tr

PANEL, EDGE, TILE = "#170f24", "#2b1c44", "#120c1c"
GOLD = "#b69cff"
COLORS = ("#ffffff", "#3cff14", "#00e5ff", "#ff2bd1", "#ffe600", "#ff3b3b", "#a98bff")
SHAPES = ("Точка", "Крест", "Крест + точка", "Крест с зазором", "Т-образный",
          "Круг", "Круг + точка", "Круг + крест", "Кольцо с разрывами", "Квадрат",
          "Ромб", "Треугольник", "Шеврон", "Звезда", "Косой крест",
          "Скобки", "Четыре точки", "Жирный плюс", "Планета", "Снайпер")
DEFAULT = {"shape": "Крест + точка", "color": "#ffffff", "size": 5, "width": 2, "gap": 3,
           "dot": 0, "outline": 1}
SLIDERS = (("size", "Размер", 1, 20), ("width", "Толщина", 1, 6), ("gap", "Зазор", 0, 15),
           ("dot", "Точка в центре", 0, 5), ("outline", "Обводка", 0, 3))


def heading(app, title):
    app.line_of_text(tr(title), 18, bold=True)
    app.line_of_text(tr("Только предпросмотр: в игре ничего не меняется."), 9, MUTE)


def outline(box, x, y, w, h, r=14, color=EDGE, tags=()):
    points = (x + r, y, x + r, y, x + w - r, y, x + w - r, y, x + w, y, x + w, y + r, x + w, y + r,
              x + w, y + h - r, x + w, y + h - r, x + w, y + h, x + w - r, y + h, x + w - r, y + h,
              x + r, y + h, x + r, y + h, x, y + h, x, y + h - r, x, y + h - r, x, y + r, x, y + r, x, y)
    box.create_polygon(*points, smooth=True, fill="", outline=color, width=1, tags=tags)


def panel(app, w, h, pady=4):
    """Блок с закруглённым контуром поверх фона."""
    box = app.block(w, h, pady)
    outline(box, 0, 0, w, h)
    return box


def hit(box, x, y, w, h, tag):
    """Прозрачная картинка, чтобы нажималась вся площадь, а не только контур."""
    box.images.append(tk.PhotoImage(width=w, height=h))
    box.create_image(x, y, image=box.images[-1], anchor="nw", tags=tag)


def draw(canvas, cx, cy, data, zoom, tag="aim", color=None):
    """Рисует прицел: сначала чёрная обводка, поверх неё цвет."""
    s, w, g = data["size"] * zoom, data["width"] * zoom, data["gap"] * zoom
    shape, color = data["shape"], color or data["color"]
    layers = [(data["outline"] * zoom, "#020103")] if data["outline"] else []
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
    row = app.block(760, 34, 2)
    chosen = [current]
    for i, color in enumerate(COLORS):
        x, tag = 2 + i * 38, f"c{i}"
        row.images.append(pill(24, 24, color, bg=None))
        row.create_oval(x, 2, x + 30, 32, outline=GOLD, width=2, tags=(f"ring{i}", "ring"),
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

    outline(view, 634, 8, 116, 100, 10)
    view.create_text(692, 118, text=tr("ЛУПА"), fill=MUTE, font=("Segoe UI", 8))

    grid = app.block(760, 212, 2)
    tiles = {}

    def paint_tile(name):
        state, back, label = tiles[name]
        grid.itemconfig(back, outline=mix(EDGE, GOLD, state["level"] / 8))
        grid.itemconfig(label, fill=mix(MUTE, GOLD, state["level"] / 8))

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
        hit(grid, x, y, 146, 48, tag)
        outline(grid, x, y, 146, 48, 11, mix(EDGE, GOLD, level / 8), (tag, f"b{i}"))
        back = f"b{i}"
        icon = {**DEFAULT, "shape": name, "size": 4, "gap": 2, "width": 2, "outline": 0}
        draw(grid, x + 73, y + 18, icon, 1, tag)
        label = grid.create_text(x + 73, y + 38, text=tr(name), fill=mix(MUTE, GOLD, level / 8),
                                 font=("Segoe UI", 8, "bold"), tags=tag)
        tiles[name] = ({"level": level}, back, label)
        grid.tag_bind(tag, "<Button-1>", lambda e, n=name: choose(n))
        grid.tag_bind(tag, "<Enter>", lambda e, n=name: glow(n, True))
        grid.tag_bind(tag, "<Leave>", lambda e, n=name: glow(n, False))

    def pick_color(color):
        data["color"] = color
        app.save(crosshair=data)
        redraw()

    swatches(app, None, data["color"], pick_color)
    box = panel(app, 760, 132)
    box.images = [pill(18, 18, "#ffffff", bg=None), pill(24, 24, "#ffffff", bg=None, edge=GOLD)]
    for i, (key, label, low, high) in enumerate(SLIDERS):
        slider(app, box, 20 + i % 2 * 380, 10 + i // 2 * 40, 340, data, key, tr(label), low, high, redraw)
    redraw()


def slider(app, box, x, y, width, data, key, label, low, high, changed):
    """Жёлтый ползунок: кружок плавно едет за мышью."""
    tag, line_y = f"sl_{key}", y + 27
    state = {"pos": (data[key] - low) / (high - low)}
    box.create_text(x, y + 8, text=label, anchor="w", fill=INK, font=("Segoe UI", 10, "bold"))
    number = box.create_text(x + width, y + 8, anchor="e", fill=GOLD, font=("Consolas", 10))
    box.create_line(x, line_y, x + width, line_y, width=6, capstyle="round", fill="#2f1e4a", tags=tag)
    bar = box.create_line(x, line_y, x, line_y, width=6, capstyle="round", fill=GOLD, tags=tag)
    knob = box.create_image(x, line_y, image=box.images[0], tags=tag)
    # Невидимая полоса пошире, чтобы по ползунку было легко попасть
    hit(box, x - 10, int(line_y) - 11, width + 20, 22, tag)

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
    view = panel(app, 760, 220, 8)
    for x1, y1, x2, y2 in ((40, 180, 520, 70), (160, 200, 700, 90), (60, 90, 420, 40)):
        view.create_line(x1, y1, x2, y2, fill=color, width=3, capstyle="round")

    def pick(value):
        app.save(tracer={"color": value})
        app.open("Трассеры")

    swatches(app, None, color, pick)
