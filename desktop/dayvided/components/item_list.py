"""列表仅绘制当前视口，滚动位置和键盘焦点均按行管理。"""
from __future__ import annotations

import tkinter as tk

from dayvided.components.theme import (
    BG, GREEN, INK, LINE, MUTED, TEXT, TINT, WHITE, font, px, rounded,
)
from dayvided.models import money

COLORS = {
    "相机": ("#FCECDC", "#B8642D"), "镜头": ("#FCECDC", "#B8642D"),
    "闪光灯": ("#FCECDC", "#B8642D"), "手机": ("#E7EFFF", "#426BB2"),
    "平板": ("#E7EFFF", "#426BB2"), "显示器": ("#E7EFFF", "#426BB2"),
    "蓝牙耳机": ("#F0EAFC", "#7657AD"), "头戴耳机": ("#F0EAFC", "#7657AD"),
    "智能手表": ("#FCE6E8", "#B54E62"), "键盘": ("#E9EFF6", "#4E6680"),
    "鼠标": ("#E9EFF6", "#4E6680"),
}


class ItemList(tk.Canvas):
    def __init__(self, parent, edit, sort, empty_action):
        super().__init__(parent, bg=BG, bd=0, highlightthickness=0, takefocus=1, height=1)
        self.art = parent.art
        self.edit, self.sort, self.empty_action = edit, sort, empty_action
        self.header, self.step = px(43), px(76)
        self.page = 1
        self.rows, self.columns = [], []
        self.order, self.ascending, self.has_items = "", True, False
        self.offset = 0
        self.selected = self.hovered = self.drag = None
        self.bind("<Configure>", self.draw)
        self.bind("<Motion>", self._motion)
        self.bind("<Leave>", lambda _: self._highlight(None))
        self.bind("<ButtonPress-1>", self._click)
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<B1-Motion>", self._drag)
        self.bind("<MouseWheel>", lambda e: self.scroll(-int(e.delta / 120) or (-1 if e.delta > 0 else 1)))
        self.bind("<Button-4>", lambda _: self.scroll(-1))
        self.bind("<Button-5>", lambda _: self.scroll(1))
        self.bind("<FocusIn>", self._focus)
        self.bind("<FocusOut>", lambda _: self._highlight(None))
        for key in ("Up", "Down", "Prior", "Next", "Home", "End", "Return", "space"):
            self.bind(f"<{key}>", self._key)

    @property
    def limit(self):
        return max(0, len(self.rows)-self.page)

    def show(self, rows, order, ascending, has_items, reset=True, reveal=None):
        self.rows, self.order, self.ascending = rows, order, ascending
        self.has_items = has_items
        self.selected = None
        if reset:
            self.offset = 0
        if reveal is not None:
            self.selected = next((i for i, r in enumerate(rows) if r.item.id == reveal), None)
            if self.selected is not None:
                self._reveal()
        self.draw()

    def _reveal(self):
        self.offset = max(0, self.selected-self.page+1, min(self.offset, self.selected))

    def scroll(self, amount):
        new = min(self.limit, max(0, self.offset+amount))
        if new != self.offset:
            self.offset = new
            if self.selected is not None:
                self.selected = min(max(self.selected, new), new + self.page - 1)
            self.draw()
            if self.focus_get() is self:
                self._highlight(self.selected)

    def _focus(self, event):
        if self.rows:
            if self.selected is None or not self.offset <= self.selected < self.offset+self.page:
                self.selected = self.offset
            self._highlight(self.selected)

    def _key(self, event):
        if not self.rows:
            if event.keysym in ("Return", "space"):
                self.empty_action()
            return
        key = event.keysym
        if key in ("Return", "space"):
            if self.selected is not None:
                self.edit(self.rows[self.selected].item)
            return
        delta = {"Up": -1, "Down": 1, "Prior": -self.page, "Next": self.page,
                 "Home": -len(self.rows), "End": len(self.rows)}[key]
        self.selected = max(0, min(len(self.rows)-1, (self.selected or 0)+delta))
        self._reveal()
        self.draw()
        self._highlight(self.selected)

    def _target(self, event):
        if event.y < self.header:
            for left, right, name in self.columns:
                if left <= event.x <= right:
                    return name
            return None
        i = self.offset + int((event.y-self.header)//self.step)
        if self.offset <= i < min(self.offset+self.page, len(self.rows)):
            return i
        if not self.rows and self.find_withtag("action"):
            l, t, r, b = self.bbox("action")
            if l < event.x < r and t < event.y < b:
                return "action"
        return None

    def _highlight(self, index):
        if self.hovered != index:
            self.itemconfigure(f"bg{self.hovered}", fill=WHITE)
            self.hovered = index
            if index is not None:
                self.itemconfigure(f"bg{index}", fill="#EFF8F6")

    def _motion(self, event):
        target = self._target(event)
        self.configure(cursor="hand2" if target is not None else "")
        self._highlight(target if isinstance(target, int) else None)

    def _click(self, event):
        self.focus_set()
        self.pressed = self._target(event)
        if self.limit and event.x >= self.winfo_width()-px(12) and event.y > self.header:
            self.pressed = None
            self.drag = (event.y, self.offset)
            if not self.thumb_top <= event.y <= self.thumb_top+self.thumb:
                self.scroll(self.page if event.y > self.thumb_top else -self.page)

    def _drag(self, event):
        if self.drag:
            y, offset = self.drag
            dest = offset + round((event.y-y)*self.limit/max(1, self.track-self.thumb))
            self.scroll(dest-self.offset)

    def _release(self, event):
        self.drag = None
        target = self._target(event)
        if target is None or target != getattr(self, "pressed", None):
            return
        if target == "action":
            self.empty_action()
        elif isinstance(target, str):
            self.sort(target)
        else:
            self.selected = target
            self.edit(self.rows[target].item)

    def draw(self, event=None):
        w, h = self.winfo_width(), self.winfo_height()
        if w <= 5 or h <= 5:
            return
        self.delete("all")
        self.hovered = None
        # 让可见区域恰好容纳整数行，底部不留下被切断的文字。
        available = max(1, h-self.header)
        self.page = max(1, round(available/px(74)))
        self.step = min(px(90), available/self.page)
        self.offset = min(self.offset, self.limit)
        rounded(self, 0, 0, w, h, px(14), WHITE)
        rounded(self, 0, 0, w, self.header, px(14), "#EBF0F0")
        self.create_rectangle(0, self.header//2, w, self.header, fill="#EBF0F0", outline="")
        self.compact = w < px(735)
        self.pad = px(13 if self.compact else 21)
        right = w-px(39)
        self.anchors = [self.pad, right*.455, right*.64, right*.817, right]
        self.columns = []
        titles = ("物品名称", "购买时间", "使用天数", "购买价格", "净成本", "日均成本")
        for i, name in enumerate(titles, -1):
            selected = self.order == name
            text = "物品" if i == -1 else name
            if selected:
                text += " ↑" if self.ascending else " ↓"
            x = self.anchors[i] if i > 0 else self.pad + (px(53) if i == 0 else 0)
            self.create_text(x, self.header/2, text=text, anchor="e" if i > 0 else "w",
                             fill=GREEN if selected else MUTED, font=font(13, selected))
            if i == -1:
                self.create_text(self.pad+px(44), self.header/2, text="/", font=font(13), fill=MUTED)
                self.columns.append((0, self.pad+px(44), name))
            elif i == 0:
                self.columns.append((x-px(8), x+px(74), name))
            else:
                self.columns.append((x-px(80), x+px(8), name))
        if not self.rows:
            y = (h+self.header)/2
            self.create_text(w/2, y-px(21), text="没有匹配的物品" if self.has_items else "还没有记录物品",
                             font=font(17, True), fill=TEXT)
            rounded(self, w/2-px(68), y+px(4), w/2+px(68), y+px(42), px(9), TINT, tags="action")
            self.create_text(w/2, y+px(23), text="清除筛选" if self.has_items else "＋ 添加第一件",
                             font=font(14, True), fill=GREEN, tags="action")
            return
        for i in range(self.offset, min(len(self.rows), self.offset+self.page)):
            self._row(i, self.header+(i-self.offset)*self.step, w)
        if self.limit:
            self.track = h-self.header-px(12)
            self.thumb = max(px(30), self.track*self.page/len(self.rows))
            self.thumb_top = self.header+px(6)+(self.track-self.thumb)*self.offset/self.limit
            rounded(self, w-px(8), self.thumb_top, w-px(3), self.thumb_top+self.thumb,
                    px(3), "#C5D4D2")

    def _row(self, i, top, w):
        row = self.rows[i]
        it = row.item
        y = top+self.step/2
        rounded(self, 0, top, w, top+self.step, px(12), WHITE, tags=f"bg{i}")
        if i > self.offset:
            self.create_line(self.pad, top, w-self.pad, top, fill=LINE)
        box = px(36 if self.compact else 44)
        x = self.pad
        bg, fg = COLORS.get(it.image_type, (TINT, GREEN))
        if it.is_retired:
            bg, fg = "#EEF1F2", MUTED
        rounded(self, x, y-box/2, x+box, y+box/2, px(12), bg)
        self.create_image(x+box/2, y, image=self.art.icon(it.image_type, 22 if self.compact else 26, fg))
        x += box+px(10 if self.compact else 14)
        style = font(14 if self.compact else 16, True)
        cap = self.anchors[1]-px(72)-x
        name = self.art.fit(style, it.name, cap)
        self.create_text(x, y-px(11), text=name, anchor="w", font=style, fill=INK)
        self.create_text(x, y+px(13), text=it.buy_date, anchor="w", font=font(12, number=True), fill=MUTED)
        badge = x+px(74)
        rounded(self, badge, y+px(4), badge+px(36), y+px(22), px(6), "#EDF0F1" if it.is_retired else TINT)
        self.create_text(badge+px(18), y+px(13), text="退役" if it.is_retired else "现役",
                         font=font(11), fill=MUTED if it.is_retired else GREEN)
        for j, val in enumerate((f"{row.days:,} 天", money(it.price), money(row.net), money(row.daily)), 1):
            size = (14 if self.compact else 16) + (1 if j == 4 else 0)
            width = self.anchors[j]-self.anchors[j-1]-px(8)
            while size > 10 and self.art.measure(font(size, j == 4, True), val) > width:
                size -= 1
            self.create_text(self.anchors[j], y, text=val, anchor="e", font=font(size, j == 4, True),
                             fill=GREEN if j == 4 else TEXT)
        x = w-px(21)
        self.create_line(x-px(3), y-px(5), x+px(2), y, x-px(3), y+px(5),
                         width=px(1.5), fill="#9BADAC")
