"""桌面工具栏的单选与操作菜单。"""
from __future__ import annotations

import sys
import tkinter as tk
from collections.abc import Callable
from dataclasses import dataclass

from dayvided.components.theme import (
    BG, BORDER, DARK, GREEN, INK, LINE, MUTED, TINT, WHITE, font, px, rounded,
)


@dataclass(frozen=True)
class MenuItem:
    title: str
    command: Callable
    icon: str = ""
    hint: str = ""
    separator: bool = False
    shortcut: str = ""


class Popup(tk.Toplevel):
    def __init__(self, anchor, items: list[MenuItem], selected: int | None = None):
        host = anchor.winfo_toplevel()
        super().__init__(host)
        self.withdraw()
        self.overrideredirect(True)
        self.transient(host)
        self.anchor, self.items, self.selected = anchor, items, selected
        self.active, self.pressed = selected, None
        self.previous = host.focus_get()
        self.width = px(232 if selected is None else 174)
        self.step = px(39)
        y = px(7)
        self.tops = []
        for item in items:
            if item.separator:
                y += px(11)
            self.tops.append(y)
            y += self.step
        height = y + px(7)
        bg = WHITE
        if sys.platform == "win32":
            bg = "#FEFFFF"
            self.attributes("-transparentcolor", bg)
        self.panel = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self.panel.pack(fill="both", expand=True)
        rounded(self.panel, 1, 1, self.width-1, height-1, px(14), WHITE, BORDER)
        for i, top in enumerate(self.tops):
            item = items[i]
            if item.shortcut:
                self.bind(f"<{item.shortcut}>", lambda _, index=i: self._choose(index))
            if item.separator:
                self.panel.create_line(px(16), top-px(6), self.width-px(16), top-px(6), fill=LINE)
            self._draw(i)

        self.bind("<Motion>", self._motion)
        self.panel.bind("<Leave>", lambda _: self._highlight(None))
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<Button-3>", self.close)
        self.bind("<Escape>", self.close)
        self.bind("<Tab>", self.close)
        self.bind("<FocusOut>", lambda _: self.close(restore=False))
        self.protocol("WM_DELETE_WINDOW", self.close)
        for key in ("Up", "Down", "Home", "End", "Return", "space"):
            self.bind(f"<{key}>", self._key)

        x = anchor.winfo_rootx() + anchor.winfo_width() - self.width
        y = anchor.winfo_rooty() + anchor.winfo_height() + px(5)
        if y + height > self.winfo_screenheight() - px(48):
            y = max(0, anchor.winfo_rooty() - height - px(5))
        self.geometry(f"{self.width}x{height}+{x}+{y}")
        anchor.expanded = True
        anchor.draw()
        self.deiconify()
        self.lift()
        self.focus_set()
        self.grab_set()

    def _draw(self, index):
        panel, item = self.panel, self.items[index]
        tag = f"row{index}"
        panel.delete(tag)
        top = self.tops[index]
        y = top + self.step/2
        current, active = index == self.selected, index == self.active
        if current or active:
            fill = TINT if current or self.selected is None else BG
            if current and active:
                fill = "#D4EFE6"
            rounded(panel, px(7), top+1, self.width-px(7), top+self.step-1, px(9),
                    fill, tags=tag)
        if item.icon:
            icon = self.master.art.symbol(item.icon, 18, GREEN if active else MUTED)
            panel.create_image(px(27), y, image=icon, tags=tag)
        elif current:
            panel.create_line(px(19), y, px(24), y+px(5), px(33), y-px(5), width=px(2),
                              joinstyle="round", capstyle="round", fill=GREEN, tags=tag)
        panel.create_text(px(46), y, text=item.title, anchor="w", font=font(14, current),
                          fill=DARK if current or active else INK, tags=tag)
        if item.hint or item.shortcut:
            panel.create_text(self.width-px(20), y, anchor="e", text=item.hint or item.shortcut,
                              font=font(12, number=bool(item.icon)),
                              fill=GREEN if current else MUTED, tags=tag)

    def _target(self, event):
        x, y = event.x_root-self.winfo_rootx(), event.y_root-self.winfo_rooty()
        if px(6) <= x < self.width-px(6):
            for i, top in enumerate(self.tops):
                if top <= y < top+self.step:
                    return i
        return None

    def _highlight(self, index):
        if index == self.active:
            return
        old, self.active = self.active, index
        if old is not None:
            self._draw(old)
        if index is not None:
            self._draw(index)

    def _motion(self, event):
        target = self._target(event)
        self.panel.configure(cursor="hand2" if target is not None else "")
        self._highlight(target)

    def _press(self, event):
        self.pressed = self._target(event)

    def _release(self, event):
        if self.pressed is not None and self.pressed == self._target(event):
            self._choose(self.pressed)
        else:
            self.close()

    def _key(self, event):
        key = event.keysym
        if key in ("Return", "space"):
            if self.active is not None:
                self._choose(self.active)
        elif key in ("Home", "End") or self.active is None:
            self._highlight(0 if key in ("Home", "Down") else len(self.items)-1)
        else:
            self._highlight((self.active + (1 if key == "Down" else -1)) % len(self.items))
        return "break"

    def _choose(self, index):
        self.close()
        self.items[index].command()

    def close(self, event=None, restore=True):
        self.grab_release()
        # Windows 销毁焦点所在的无边框窗口后，主窗口可能失去键盘焦点。
        if restore:
            (self.previous or self.anchor).focus_set()
        self.destroy()
        self.anchor.expanded = False
        self.anchor.draw()
        return "break"
