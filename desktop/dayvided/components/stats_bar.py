"""概览。山景随宽度伸缩，数值更新不重画背景。"""
import tkinter as tk

from dayvided.components.theme import BG, WHITE, font, px, rounded
from dayvided.models import money


def landscape(canvas, width, height):
    # 右侧用相对坐标，给统计数字留出空间。
    unit = min(width / 980, height / 136)
    x0 = width - unit*320
    y0 = height - unit*136

    def points(coords):
        return [(x0+x*unit, y0+y*unit) for x, y in coords]

    def shape(color, coords):
        canvas.create_polygon(points(coords), fill=color, outline="")

    for r, color in [(42, "#185451"), (32, "#235E57"), (23, "#FFCD85")]:
        canvas.create_oval(points([(220-r, 57-r), (220+r, 57+r)]), fill=color, outline="")
    for x, y, size in [(126, 34, 6), (144, 27, 4), (156, 39, 3)]:
        canvas.create_line(points([(x-size,y), (x,y+size*.55), (x+size,y-1)]),
                           fill="#A9CEC0", width=px(1.2), smooth=True)
    shape("#498579", [(8,127),(55,94),(68,96),(119,66),(143,75),(183,51),
                      (234,81),(283,61),(320,76),(320,118),(304,136),(8,136)])
    shape("#306E66", [(0,136),(45,107),(78,91),(122,83),(147,87),(196,73),
                      (226,77),(272,55),(284,58),(320,39),(320,118),(304,136)])
    shape("#215F59", [(13,136),(76,96),(90,91),(103,92),(139,78),(182,94),
                      (221,99),(258,89),(320,64),(320,118),(304,136)])
    shape("#154D4A", [(0,136),(35,121),(63,118),(105,101),(151,106),
                      (190,119),(245,108),(286,89),(320,87),(320,118),(304,136)])
    shape("#0C3C3B", [(126,136),(190,126),(227,120),(283,106),(320,95),
                      (320,118),(304,136)])
    for x, y, h in [(214,125,14),(230,123,24),(239,124,16),(259,117,33),
                     (272,114,25),(285,109,49),(299,109,38),(309,105,24)]:
        for i in range(3):
            half = h*(.12+.035*i)
            top = y-h+i*h*.23
            shape("#0C3C3B", [(x-half,top+h*.54),(x,top),(x+half,top+h*.54)])


class StatsBar(tk.Canvas):
    def __init__(self, parent):
        super().__init__(parent, bg=BG, height=px(136), highlightthickness=0, bd=0)
        self.art = parent.art
        self.view = None
        self.bind("<Configure>", self._resize)

    def _resize(self, _):
        w, h = self.winfo_width(), self.winfo_height()
        self.delete("all")
        rounded(self, 0, 0, w, h, px(18), "#104947")
        landscape(self, w, h)
        self.refresh(self.view)

    def refresh(self, view):
        self.view = view
        self.delete("metric")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 10 or view is None:
            return
        metrics = [("日均总成本", money(view.daily), "/ 天"),
                   ("现役总资产", money(view.assets), ""),
                   ("物品数量", str(len(view.rows)), "件")]
        pad = min(px(32), w*.034)
        for index, (name, value, suffix) in enumerate(metrics):
            x = pad + (0, .292, .588)[index]*w
            if index:
                self.create_line(x-pad, h*.29, x-pad, h*.72, fill="#44716C", tags="metric")
            self.create_text(x, h*.325, text=name, font=font(14), anchor="w",
                             fill="#B9DCD3", tags="metric")
            size = 36 if index == 0 else 30
            cap = w*.29 - 2*pad - (px(32) if suffix else 0)
            while size > 12 and self.art.measure(font(size, True, True), value) > cap:
                size -= 1
            style = font(size, True, True)
            self.create_text(x, h*.62, text=value, anchor="w", font=style,
                             fill="#FFDA9A" if index == 0 else WHITE, tags="metric")
            if suffix:
                self.create_text(x+self.art.measure(style, value)+px(8), h*.66, text=suffix,
                                 anchor="w", font=font(14), fill="#C3DFD7", tags="metric")
