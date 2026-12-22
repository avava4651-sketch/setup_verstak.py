"""Готовит фон главной из moon.gif: python make_bg.py (нужен Pillow). Результат в папке bg."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageSequence

W, H, BG = 1000, 660, (11, 11, 12)
OPACITY = 0.68  # насколько видна гифка: 1 — полностью, 0 — не видна
# Полупрозрачные подложки (x, y, ширина, высота), чтобы текст читался
PANELS = [(6, 46, 198, 560), (220, 392, 760, 82)]
PANELS += [(220 + i % 3 * 256, 482 + i // 3 * 60, 248, 52) for i in range(6)]


def layer():
    big = Image.new("RGBA", (W * 2, H * 2))
    draw = ImageDraw.Draw(big)
    for x, y, w, h in PANELS:
        draw.rounded_rectangle((x * 2, y * 2, (x + w) * 2, (y + h) * 2), 28,
                               fill=(16, 16, 19, 170), outline=(255, 255, 255, 34), width=2)
    return big.resize((W, H), Image.LANCZOS)


def shade():
    """Мягкое затемнение под заголовком слева."""
    row = Image.new("L", (W, 1))
    row.putdata([round(150 * max(0, min(1, (640 - x) / 300))) for x in range(W)])
    return row.resize((W, H))


out = Path("bg")
out.mkdir(exist_ok=True)
panels, dark = layer(), shade()
for i, frame in enumerate(ImageSequence.Iterator(Image.open("moon.gif"))):
    frame = frame.convert("RGB")
    scale = max(W / frame.width, H / frame.height)
    frame = frame.resize((round(frame.width * scale), round(frame.height * scale)), Image.LANCZOS)
    x, y = (frame.width - W) // 2, (frame.height - H) // 2
    frame = Image.blend(Image.new("RGB", (W, H), BG), frame.crop((x, y, x + W, y + H)), OPACITY)
    frame.paste(BG, (0, 0), dark)
    frame = Image.alpha_composite(frame.convert("RGBA"), panels).convert("RGB")
    frame.quantize(256, dither=Image.Dither.FLOYDSTEINBERG).save(out / f"{i:02}.gif")
