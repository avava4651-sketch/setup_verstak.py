"""Готовит фон из видео: python make_bg.py исходник.mp4 (нужен ffmpeg). Результат: bg.mp4.

Вертикальный ролик поворачивается набок, обрезается под окно 1000x660 и красится в фиолетовый.
"""
import subprocess
import sys

DARK, LINE = (13, 9, 21), (124, 92, 200)  # цвет подложки и линий

# яркость исходника 0..255 растягивается между двумя цветами
paint = ":".join(f"{c}='{a}+val*{b - a}/255'" for c, a, b in zip("rgb", DARK, LINE))
filters = ("transpose=1,scale=1000:660:force_original_aspect_ratio=increase:flags=lanczos,"
           f"crop=1000:660,format=gray,format=rgb24,lutrgb={paint},fps=60,format=yuv420p")
subprocess.run(["ffmpeg", "-y", "-i", sys.argv[1], "-an", "-vf", filters, "-c:v", "libx264",
                "-preset", "slow", "-crf", "26", "-movflags", "+faststart", "bg.mp4"], check=True)
