"""Фон из MP4: кадры читаются в отдельном потоке, в память заранее ничего не грузится."""
import threading
import time

import cv2
from PIL import Image, ImageTk


class Video:
    def __init__(self, path):
        self.cap = cv2.VideoCapture(str(path))
        ok, frame = self.cap.read()
        if not ok:
            raise OSError(f"Не открывается видео фона: {path}")
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 60
        first = self._convert(frame)
        self.image = ImageTk.PhotoImage(first)  # одна картинка, обновляется на месте
        self.frame = None  # свежий кадр, ещё не показанный
        self.running = threading.Event()
        self.closed = False
        self.thread = threading.Thread(target=self._decode, daemon=True)
        self.thread.start()

    @staticmethod
    def _convert(frame):
        frame = cv2.convertScaleAbs(frame, alpha=0.4, beta=7)  # фон приглушён, чтобы текст читался
        return Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))

    def _decode(self):
        next_time = time.perf_counter()
        while not self.closed:
            if not self.running.wait(0.1):
                next_time = time.perf_counter()
                continue
            ok, frame = self.cap.read()
            if not ok:  # конец ролика: сначала
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ok, frame = self.cap.read()
                if not ok:
                    return
            self.frame = self._convert(frame)
            next_time += 1 / self.fps
            pause = next_time - time.perf_counter()
            if pause > 0:
                time.sleep(pause)
            elif pause < -0.25:  # компьютер не успевает: не копим отставание
                next_time = time.perf_counter()
        self.cap.release()

    def show(self):
        """Вызывать только из главного потока."""
        frame, self.frame = self.frame, None
        if frame is not None:
            self.image.paste(frame)

    def close(self):
        self.closed = True
        self.thread.join(1)
