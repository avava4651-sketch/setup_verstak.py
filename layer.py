"""Слой: участок общего холста с фоном. Ведёт себя как маленький Canvas, но без своей подложки."""
import types


class Layer:
    count = 0

    def __init__(self, canvas, x, y):
        Layer.count += 1
        self.canvas, self.x, self.y, self.prefix = canvas, x, y, f"L{Layer.count}_"
        self.images = []

    def _tags(self, tags):
        if isinstance(tags, str):
            tags = tags.split()
        return tuple(self.prefix + tag for tag in tags) + (self.prefix + "all",)

    def _item(self, item):
        if isinstance(item, str):
            return self.prefix + item
        return item

    def _shift(self, coords):
        return [v + (self.y if i % 2 else self.x) for i, v in enumerate(coords)]

    def __getattr__(self, name):
        if name.startswith("create_"):
            def create(*coords, **options):
                options["tags"] = self._tags(options.get("tags", ()))
                return getattr(self.canvas, name)(*self._shift(coords), **options)
            return create
        return getattr(self.canvas, name)  # after, config, winfo_exists

    def itemconfig(self, item, **options):
        self.canvas.itemconfig(self._item(item), **options)

    def coords(self, item, *coords):
        self.canvas.coords(self._item(item), *self._shift(coords))

    def delete(self, item):
        self.canvas.delete(self._item(item))

    def bbox(self, item):
        box = self.canvas.bbox(self._item(item))
        return (box[0] - self.x, box[1] - self.y, box[2] - self.x, box[3] - self.y)

    def tag_bind(self, tag, event, handler):
        def local(e):
            return handler(types.SimpleNamespace(x=e.x - self.x, y=e.y - self.y,
                                                 x_root=e.x_root, y_root=e.y_root))
        self.canvas.tag_bind(self.prefix + tag, event, local)
