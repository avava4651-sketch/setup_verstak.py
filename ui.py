"""Оформление: шрифт Inter и набор линейных иконок в одном стиле."""
import functools
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageTk

ASSETS = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
FONT, BOLD = "Segoe UI", "Segoe UI"  # запасной вариант, если Inter не загрузится


def load_fonts():
    """Подключает Inter только для этой программы (в Windows не устанавливается)."""
    global FONT, BOLD
    try:
        import ctypes
        files = [ASSETS / "fonts" / f"Inter-{w}.ttf" for w in ("Regular", "SemiBold", "Bold")]
        added = [ctypes.windll.gdi32.AddFontResourceExW(str(f), 0x10, 0) for f in files]
        if all(added):
            FONT, BOLD = "Inter", "Inter SemiBold"
    except (AttributeError, OSError):
        pass


def font(size, bold=False):
    size = max(size, 9)  # мельче 9 пт читать тяжело
    if not bold:
        return (FONT, size)
    if size >= 16 or BOLD == FONT:
        return (FONT, size, "bold")
    return (BOLD, size)


def _circle(cx, cy, r):
    return ("o", cx, cy, r)


# Сетка 24x24: список точек — ломаная, "o" — окружность
SHAPES = {
    "home": [[3, 11, 12, 3, 21, 11], [5, 10, 5, 21, 19, 21, 19, 10], [10, 21, 10, 15, 14, 15, 14, 21]],
    "grid": [[4, 4, 10, 4, 10, 10, 4, 10, 4, 4], [14, 4, 20, 4, 20, 10, 14, 10, 14, 4],
             [4, 14, 10, 14, 10, 20, 4, 20, 4, 14], [14, 14, 20, 14, 20, 20, 14, 20, 14, 14]],
    "weapon": [[3, 7, 21, 7, 21, 11, 12, 11, 10, 19, 5, 19, 7, 11, 3, 11, 3, 7], [12, 11, 13, 14, 16, 11]],
    "sound": [[4, 9, 8, 9, 13, 5, 13, 19, 8, 15, 4, 15, 4, 9], [16, 9, 18, 12, 16, 15], [19, 6, 22, 12, 19, 18]],
    "spark": [[12, 3, 14, 10, 21, 12, 14, 14, 12, 21, 10, 14, 3, 12, 10, 10, 12, 3]],
    "tracer": [[4, 20, 15, 9], [4, 13, 9, 8], [11, 20, 16, 15], _circle(18, 6, 2)],
    "aim": [_circle(12, 12, 7), [12, 2, 12, 7], [12, 17, 12, 22], [2, 12, 7, 12], [17, 12, 22, 12]],
    "layout": [[3, 4, 21, 4, 21, 20, 3, 20, 3, 4], [3, 9, 21, 9], [9, 9, 9, 20]],
    "cloud": [[7, 19, 4, 17, 3, 14, 5, 11, 8, 11, 9, 7, 13, 5, 17, 7, 18, 11, 21, 13, 21, 16, 18, 19, 7, 19]],
    "snow": [[12, 2, 12, 22], [3, 7, 21, 17], [3, 17, 21, 7], [9, 4, 12, 7, 15, 4], [9, 20, 12, 17, 15, 20]],
    "shirt": [[8, 3, 3, 7, 5, 11, 7, 10, 7, 21, 17, 21, 17, 10, 19, 11, 21, 7, 16, 3, 14, 6, 10, 6, 8, 3]],
    "pen": [[4, 20, 5, 15, 16, 4, 20, 8, 9, 19, 4, 20], [13, 7, 17, 11]],
    "car": [[3, 17, 3, 12, 6, 6, 18, 6, 21, 12, 21, 17, 3, 17], [3, 12, 21, 12], [6, 17, 6, 20], [18, 17, 18, 20]],
    "gauge": [[4, 18, 3, 14, 4, 10, 7, 7, 12, 5, 17, 7, 20, 10, 21, 14, 20, 18], [12, 15, 16, 10]],
    "search": [_circle(10, 10, 6), [15, 15, 20, 20]],
    "star": [[12, 3, 14.6, 8.8, 21, 9.5, 16.2, 13.8, 17.6, 20, 12, 16.8, 6.4, 20, 7.8, 13.8, 3, 9.5, 9.4, 8.8, 12, 3]],
    "check": [[4, 12, 10, 18, 20, 6]],
    "user": [_circle(12, 8, 4), [4, 21, 5, 17, 8, 15, 16, 15, 19, 17, 20, 21]],
    "gear": [_circle(12, 12, 3), _circle(12, 12, 7), [12, 2, 12, 5], [12, 19, 12, 22], [2, 12, 5, 12],
             [19, 12, 22, 12], [5, 5, 7, 7], [17, 17, 19, 19], [5, 19, 7, 17], [17, 7, 19, 5]],
    "play": [[7, 4, 20, 12, 7, 20, 7, 4]],
    "undo": [[9, 4, 4, 9, 9, 14], [4, 9, 15, 9, 19, 11, 20, 15, 19, 18, 15, 20, 9, 20]],
    "close": [[6, 6, 18, 18], [18, 6, 6, 18]],
    "minimize": [[5, 12, 19, 12]],
    "next": [[9, 5, 16, 12, 9, 19]],
}


@functools.lru_cache(maxsize=None)
def icon(name, color, size=18, filled=False):
    """Сглаженная иконка: рисуется вчетверо крупнее и уменьшается."""
    big = size * 4
    k, w = big / 24, round(big * 1.8 / 24)
    mask = Image.new("L", (big, big))
    draw = ImageDraw.Draw(mask)

    def dot(x, y):
        draw.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=255)

    for shape in SHAPES[name]:
        if shape[0] == "o":
            cx, cy, r = (v * k for v in shape[1:])
            draw.ellipse((cx - r - w / 2, cy - r - w / 2, cx + r + w / 2, cy + r + w / 2), outline=255, width=w)
            continue
        points = [(x * k, y * k) for x, y in zip(shape[::2], shape[1::2])]
        if filled:
            draw.polygon(points, fill=255)
        draw.line(points, fill=255, width=w, joint="curve")
        for point in points:
            dot(*point)
    image = Image.new("RGBA", (size, size), color)
    image.putalpha(mask.resize((size, size), Image.LANCZOS))
    return ImageTk.PhotoImage(image)


load_fonts()
