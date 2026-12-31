"""Tk 通用控件和按当前窗口 DPI 缩放的绘图资源。"""
from __future__ import annotations

import sys
import tkinter as tk
from tkinter import font as tkfont

from PIL import Image, ImageTk

from dayvided.config import DEFAULT_ICON, ICON_MAP, ICONS_DIR

BG = "#F4F6F6"
WHITE = "#FFFFFF"
INK = "#192F32"
TEXT = "#3C5155"
MUTED = "#667A7E"
LINE = "#E2E9E9"
BORDER = "#D7E1E1"
GREEN = "#08786B"
DARK = "#065E55"
TINT = "#E4F4EF"
RED = "#C13E3A"
SCALE = 1.0


def enable_dpi():
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.user32.SetProcessDPIAware()


def px(n):
    return round(n * SCALE)


def font(size=14, bold=False, number=False):
    family = "Segoe UI" if number else "Microsoft YaHei UI"
    return family, -px(size), "bold" if bold else "normal"


class Artwork:
    """缓存归属于一个 Tk 实例，避免多次创建窗口时复用已销毁的 Tcl 图像。"""
    def __init__(self, root):
        global SCALE
        SCALE = max(1.0, round(root.winfo_fpixels("1i") / 96, 2))
        self.root = root
        self.images = {}
        self.fonts = {}

    def measure(self, style, text):
        if style not in self.fonts:
            self.fonts[style] = tkfont.Font(self.root, font=style)
        return self.fonts[style].measure(text)

    def fit(self, style, text, width):
        if self.measure(style, text) <= width:
            return text
        lo, hi = 0, len(text)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if self.measure(style, text[:mid] + "…") <= width:
                lo = mid
            else:
                hi = mid - 1
        return text[:lo] + "…"

    def icon(self, name, size, color=None):
        return self._image(ICON_MAP.get(name, DEFAULT_ICON), size, color)

    def symbol(self, name, size, color=MUTED):
        return self._image(f"ui/{name}", size, color)

    def _image(self, filename, size, color):
        key = filename, size, color
        if key not in self.images:
            try:
                with Image.open(ICONS_DIR / f"{filename}.png") as src:
                    im = src.convert("RGBA")
                    im = im.resize((px(size), px(size)), Image.Resampling.LANCZOS)
            except OSError:
                if filename != DEFAULT_ICON:
                    return self.icon(DEFAULT_ICON, size, color)
                im = Image.new("RGBA", (px(size), px(size)))
            if color:
                mask = im.getchannel("A")
                im = Image.new("RGBA", im.size, color)
                im.putalpha(mask)
            self.images[key] = ImageTk.PhotoImage(im, master=self.root)
        return self.images[key]


def rounded(canvas, x1, y1, x2, y2, radius, fill, outline="", **kwargs):
    r = min(radius, (x2 - x1) / 2, (y2 - y1) / 2)
    coords = [x1+r,y1, x2-r,y1, x2,y1, x2,y1+r, x2,y2-r, x2,y2,
              x2-r,y2, x1+r,y2, x1,y2, x1,y2-r, x1,y1+r, x1,y1]
    return canvas.create_polygon(coords, smooth=True, splinesteps=18, fill=fill,
                                 outline=outline, width=px(1), **kwargs)


def label(parent, text, size=14, color=INK, bold=False, **kw):
    return tk.Label(parent, text=text, bg=parent["bg"], fg=color, font=font(size, bold),
                    padx=0, pady=0, bd=0, anchor="w", **kw)


def frame(parent, bg=None, **kwargs):
    return tk.Frame(parent, bg=bg or parent["bg"], **kwargs)


class Button(tk.Canvas):
    def __init__(self, parent, text, command, width=100, height=36, kind="outline",
                 size=14, image=None, *, dropdown=False, symbol=None, **kw):
        super().__init__(parent, width=px(width), height=px(height), bg=parent["bg"],
                         highlightthickness=0, bd=0, cursor="hand2", takefocus=1, **kw)
        self.text, self.command, self.kind = text, command, kind
        self.image, self.size = image, size
        self.dropdown, self.symbol = dropdown, symbol
        self.expanded = False
        self.hover = False
        self.bind("<Configure>", self.draw)
        self.bind("<FocusIn>", self.draw)
        self.bind("<FocusOut>", self.draw)
        self.bind("<Enter>", lambda _: self._hover(True))
        self.bind("<Leave>", lambda _: self._hover(False))
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<Return>", self.invoke)
        self.bind("<space>", self.invoke)
        if dropdown:
            self.bind("<Down>", self.invoke)

    def _hover(self, active):
        self.hover = active
        self.draw()

    def _release(self, event):
        if 0 <= event.x < self.winfo_width() and 0 <= event.y < self.winfo_height():
            self.invoke()

    def invoke(self, event=None):
        self.command()
        return "break"

    def draw(self, event=None):
        w, h = self.winfo_width(), self.winfo_height()
        if w < 3:
            return
        self.delete("all")
        fill, fg, edge = {
            "primary": (DARK if self.hover else GREEN, WHITE, ""),
            "outline": (TINT if self.hover else WHITE, TEXT, BORDER),
            "light": ("#CDEDE3" if self.hover else TINT, DARK, ""),
            "danger": ("#FDEAE7" if self.hover else self["bg"], RED, ""),
            "plain": (TINT if self.hover else self["bg"], GREEN, ""),
        }[self.kind]
        if self.expanded:
            fill, fg, edge = TINT, DARK, GREEN
        elif self.focus_get() is self:
            edge = "#55BAAA"
        rounded(self, 1, 1, w-1, h-1, px(9), fill, edge)
        if self.image:
            self.create_image(w/2, h/2-px(10), image=self.image)
        x = w/2
        if self.dropdown:
            x -= px(10)
            cx, cy = w-px(18), h/2
            dy = px(2) * (-1 if self.expanded else 1)
            self.create_line(cx-px(4), cy-dy, cx, cy+dy, cx+px(4), cy-dy,
                             width=px(1.5), fill=fg, capstyle="round", joinstyle="round")
        elif self.symbol:
            x += px(12)
            art = self.winfo_toplevel().art
            icon = art.symbol(self.symbol, 17, GREEN if self.hover else MUTED)
            self.create_image(x-px(16)-art.measure(font(self.size), self.text)/2,
                              h/2, image=icon)
        self.create_text(x, h/2 + (px(19) if self.image else 0), text=self.text,
                         font=font(self.size, self.kind in ("primary", "light")), fill=fg)


class Field(tk.Canvas):
    def __init__(self, parent, variable, width=130, height=38, hint="", search=False):
        super().__init__(parent, width=px(width), height=px(height), bg=parent["bg"],
                         bd=0, highlightthickness=0)
        self.var, self.search = variable, search
        self.entry = tk.Entry(self, textvariable=variable, bg=WHITE, fg=INK, font=font(),
                              relief="flat", highlightthickness=0, bd=0, insertbackground=GREEN,
                              selectbackground=GREEN, selectforeground=WHITE)
        self.left = px(36 if search else 11)
        self.window = self.create_window(self.left, px(height)/2, anchor="w", window=self.entry)
        self.hint = label(self, hint, 13, MUTED)
        self.hint.configure(bg=WHITE, cursor="xterm")
        self.hint.bind("<Button-1>", lambda _: self.entry.focus_set())
        self.bind("<Configure>", self.draw)
        self.bind("<Button-1>", self.click)
        self.entry.bind("<FocusIn>", self.draw)
        self.entry.bind("<FocusOut>", self.draw)
        self.trace = variable.trace_add("write", self.draw)
        self.bind("<Destroy>", lambda _: variable.trace_remove("write", self.trace))

    def click(self, event):
        if self.search and event.x > self.winfo_width()-px(30):
            self.var.set("")
        self.entry.focus_set()

    def draw(self, *_):
        w, h = self.winfo_width(), self.winfo_height()
        if w < px(50):
            return
        self.delete("box")
        focus = self.focus_get() is self.entry
        rounded(self, 1, 1, w-1, h-1, px(9), WHITE, GREEN if focus else BORDER, tags="box")
        self.itemconfigure(self.window, width=w-self.left-px(30 if self.search else 10))
        if self.search:
            x, y = px(17), h/2-px(1)
            r = px(6)
            self.create_oval(x-r,y-r,x+r,y+r,outline=MUTED,width=px(1.5),tags="box")
            self.create_line(x+px(4),y+px(4),x+px(9),y+px(9),fill=MUTED,width=px(1.5),tags="box")
            if self.var.get():
                self.create_text(w-px(15), h/2, text="×", font=font(18), fill=MUTED, tags="box")
        if not focus and not self.var.get():
            self.hint.place(x=self.left, rely=.5, anchor="w")
        else:
            self.hint.place_forget()


class Dialog(tk.Toplevel):
    def __init__(self, master, title):
        super().__init__(master)
        self.withdraw()
        self.art = master.winfo_toplevel().art
        self.title(title)
        self.configure(bg=WHITE)
        self.transient(master.winfo_toplevel())
        self.previous = self.grab_current()
        self.previous_focus = master.focus_get()
        self.bind("<Escape>", lambda _: self.destroy())

    def show(self, width, height, resizable=False):
        host = self.master.winfo_toplevel()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = min(px(width), sw), min(px(height), sh-px(94))
        x = min(max(0, host.winfo_rootx() + (host.winfo_width()-w)//2), sw-w)
        y = min(max(px(32), host.winfo_rooty() + (host.winfo_height()-h)//2), sh-h-px(54))
        self.geometry(f"{w}x{h}+{x}+{y}")
        self.resizable(resizable, resizable)
        self.deiconify()
        self.grab_set()
        self.focus_set()

    def destroy(self):
        if self.previous_focus and self.previous_focus.winfo_exists():
            self.previous_focus.focus_set()
        super().destroy()
        if self.previous and self.previous.winfo_exists():
            self.previous.grab_set()
