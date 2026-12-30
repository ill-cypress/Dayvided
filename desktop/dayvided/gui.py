"""物有时主窗口。查询条件仅作用于内存快照，写入和刷新时才访问数据库。"""
from __future__ import annotations

import os
import sqlite3
import sys
import tkinter as tk
from datetime import date, datetime
from pathlib import Path
from tkinter import filedialog, messagebox

from PIL import Image, ImageTk

from dayvided import database, storage, transfer
from dayvided.components import theme
from dayvided.components.item_form import ItemForm
from dayvided.components.item_list import ItemList
from dayvided.components.stats_bar import StatsBar
from dayvided.components.theme import (
    BG, GREEN, MUTED, WHITE, Artwork, Button, Field, font, frame, label, px,
)
from dayvided.config import APP_ICON, ASSETS_DIR, LICENSE_PATH, PROJECT_ROOT, WINDOW_TITLE
from dayvided.journal import FILTERS, SORT_KEYS, Journal


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.withdraw()
        self.art = Artwork(self)
        self.title(f"{WINDOW_TITLE} · Dayvided")
        self.configure(bg=BG)
        self.minsize(px(620), px(445))
        state = storage.load_state()
        self.geometry(storage.geometry(state, self.winfo_screenwidth(),
                                       self.winfo_screenheight(), theme.SCALE))
        self.status, self.order, self.ascending = state["filter"], state["sort"], state["ascending"]
        self.query = tk.StringVar(self)
        self.journal = Journal([])
        self._header()
        self.stats = StatsBar(self)
        self.stats.pack(fill="x", padx=px(24))
        self._toolbar()
        self.bind("<Configure>", self._resize)
        self.table = ItemList(self, self.edit, self.sort_by, self.empty_action)
        self.table.pack(fill="both", expand=True, padx=px(24), pady=(0, px(20)))
        self.query.trace_add("write", lambda *_: self.refresh())
        self.bind("<Control-n>", lambda _: self.edit())
        self.bind("<Control-f>", self.search)
        self.bind("<Escape>", lambda _: self.query.set(""))
        self.bind("<F5>", lambda _: self.reload())
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.reload()
        self._check_day()
        self.deiconify()

    def _resize(self, event):
        if event.widget is self:
            height = px(92 if event.height < px(610) else 136)
            if int(self.stats["height"]) != height:
                self.stats.configure(height=height)

    def _header(self):
        head = frame(self)
        head.pack(fill="x", padx=px(24), pady=px(19))
        try:
            if sys.platform == "win32":
                self.iconbitmap(default=str(ASSETS_DIR / APP_ICON))
            with Image.open(ASSETS_DIR / "dayvided_icon.png") as src:
                self.logo = ImageTk.PhotoImage(src.resize((px(39), px(39)), Image.Resampling.LANCZOS))
            tk.Label(head, image=self.logo, bg=BG, bd=0).pack(side="left", padx=(0, px(10)))
        except (OSError, tk.TclError):
            pass
        label(head, WINDOW_TITLE, 23, bold=True).pack(side="left")
        frame(head, "#CCD9D8", width=px(1), height=px(19)).pack(side="left", padx=px(16))
        self.day = label(head, "", 13, MUTED)
        self.day.pack(side="left")
        Button(head, "＋ 添加物品", self.edit, 122, 39, "primary", 15).pack(side="right")
        self.data_button = Button(head, "数据管理  ▾", self.data_menu, 112, 39)
        self.data_button.pack(side="right", padx=px(10))

    def _toolbar(self):
        bar = frame(self)
        bar.pack(fill="x", padx=px(24), pady=px(17))
        self.tabs = []
        for status in FILTERS:
            btn = Button(bar, status, lambda s=status: self.filter_by(s), 83, 37, size=14)
            btn.pack(side="left", padx=(0, px(4)))
            self.tabs.append(btn)
        self.direction = Button(bar, "", self.reverse, 42, 37, size=19)
        self.direction.pack(side="right")
        self.sort_button = Button(bar, "", self.sort_menu, 113, 37)
        self.sort_button.pack(side="right", padx=px(6))
        self.field = Field(bar, self.query, 252, 37, "搜索物品、备注或附加项", True)
        self.field.pack(side="right", padx=(px(6), px(5)))
        self.field.entry.bind("<Return>", lambda _: self.table.focus_set())
        bar.bind("<Configure>", self._resize_bar)

    def _resize_bar(self, event):
        compact = event.width < px(715)
        for btn in self.tabs:
            btn.configure(width=px(68 if compact else 83))
        width = min(px(264), event.width-px(406 if compact else 453))
        self.field.configure(width=width)
        self.field.hint.configure(text="搜索" if width < px(215) else "搜索物品、备注或附加项")

    def search(self, event):
        self.field.entry.focus_set()
        self.field.entry.selection_range(0, "end")
        return "break"

    def _menu(self, anchor, choices):
        if hasattr(self, "menu"):
            self.menu.destroy()
        self.menu = tk.Menu(self, tearoff=False, font=font(14), bg=WHITE, activebackground=GREEN)
        for title, command in choices:
            self.menu.add_command(label=title, command=command)
        try:
            self.menu.tk_popup(anchor.winfo_rootx(), anchor.winfo_rooty()+anchor.winfo_height())
        finally:
            self.menu.grab_release()

    def data_menu(self):
        options = [("导出跨端账本（JSON）", self.send_book),
                   ("导入跨端账本（JSON）", self.receive_book),
                   ("导出当前清单为 CSV", lambda: self.export(False)),
                   ("备份完整账本", lambda: self.export(True)),
                   ("刷新账本    F5", self.reload)]
        if sys.platform == "win32":
            options.append(("打开数据目录", lambda: os.startfile(PROJECT_ROOT)))
        options.append(("关于物有时", self.about))
        self._menu(self.data_button, options)

    def about(self):
        dialog = tk.Toplevel(self)
        dialog.title("关于物有时")
        dialog.transient(self)
        dialog.configure(bg=BG)
        dialog.geometry(f"{px(570)}x{px(440)}")
        label(dialog, "物有时 · Dayvided", 21, bold=True).pack(pady=(px(16), px(6)))
        label(dialog, "© 2026 ill-cypress 和贡献者  ·  GPL-3.0-only  ·  不附带任何担保", 13, MUTED).pack()
        label(dialog, "https://github.com/ill-cypress/Dayvided", 13, GREEN).pack(pady=px(6))
        panel = frame(dialog)
        panel.pack(fill="both", expand=True, padx=px(16), pady=px(12))
        bar = tk.Scrollbar(panel)
        bar.pack(side="right", fill="y")
        body = tk.Text(panel, wrap="word", font=font(13), padx=px(10), pady=px(8),
                       yscrollcommand=bar.set, relief="flat")
        body.pack(fill="both", expand=True)
        bar.configure(command=body.yview)
        body.insert("1.0", LICENSE_PATH.read_text(encoding="utf-8"))
        body.configure(state="disabled")
        dialog.bind("<Escape>", lambda _: dialog.destroy())
        dialog.grab_set()

    def send_book(self):
        path = filedialog.asksaveasfilename(
            parent=self, title="导出完整账本", defaultextension=".json",
            filetypes=[("物有时账本", "*.json")],
            initialfile=f"物有时_{datetime.now():%Y%m%d_%H%M%S}.dayvided.json")
        if path:
            try:
                transfer.export(Path(path))
            except (OSError, ValueError, sqlite3.Error, ArithmeticError) as exc:
                messagebox.showerror("导出失败", str(exc), parent=self)
                return
            messagebox.showinfo("已导出完整账本", f"请在另一端导入此文件。\n{path}", parent=self)

    def receive_book(self):
        path = filedialog.askopenfilename(parent=self, title="选择跨端账本",
                                          filetypes=[("物有时账本", "*.json")])
        if not path:
            return
        try:
            items = transfer.preview(Path(path))
            count = sum(len(it.additional_entries) for it in items)
            if not messagebox.askyesno(
                    "替换本机完整账本？",
                    f"将导入 {len(items)} 件物品、{count} 笔收支。\n"
                    "当前账本将先自动备份，再全部替换。两份数据不会合并。",
                    icon="warning", default="no", parent=self):
                return
            backup = database.replace_all(items)
        except (OSError, ValueError, sqlite3.Error, ArithmeticError) as exc:
            messagebox.showerror("导入失败，未替换账本", str(exc), parent=self)
            return
        self.status = "全部"
        self.query.set("")
        self.reload()
        messagebox.showinfo("导入完成", f"原账本已备份到\n{backup}", parent=self)

    def export(self, backup):
        suffix = ".db" if backup else ".csv"
        name = "账本备份" if backup else "物品清单"
        dest = filedialog.asksaveasfilename(
            parent=self, title=name, defaultextension=suffix, filetypes=[(name, "*"+suffix)],
            initialfile=f"物有时_{name}_{datetime.now():%Y%m%d_%H%M%S}{suffix}")
        if dest:
            try:
                storage.export(Path(dest), None if backup else self.view.rows)
            except (OSError, ValueError, sqlite3.Error) as exc:
                messagebox.showerror("写入失败", str(exc), parent=self)
                return
            messagebox.showinfo("已保存", f"{name}已保存到\n{dest}", parent=self)

    def sort_menu(self):
        self._menu(self.sort_button, [(name, lambda n=name: self.sort_by(n)) for name in SORT_KEYS])

    def sort_by(self, name):
        if self.order == name:
            self.reverse()
        else:
            self.order = name
            self.refresh()

    def reverse(self):
        self.ascending = not self.ascending
        self.refresh()

    def filter_by(self, name):
        self.status = name
        self.refresh()

    def empty_action(self):
        if self.journal.rows:
            self.status = "全部"
            self.query.set("")
        else:
            self.edit()

    def _check_day(self):
        if self.journal.today != date.today():
            self.reload()
        self.after(30000, self._check_day)

    def reload(self, reveal=None):
        try:
            self.journal = Journal(database.get_all_items())
        except (sqlite3.Error, ValueError, ArithmeticError) as exc:
            messagebox.showerror("加载账本失败", str(exc), parent=self)
            if hasattr(self, "view"):
                return
        today = self.journal.today
        self.day.configure(text=f"{today:%Y年%m月%d日}  星期{'一二三四五六日'[today.weekday()]}")
        self.refresh(reset=False, reveal=reveal)
        if reveal and not any(r.item.id == reveal for r in self.view.rows):
            self.status = "全部"
            self.query.set("")
            self.refresh(reveal=reveal)

    def refresh(self, reset=True, reveal=None):
        self.view = self.journal.select(self.status, self.order, self.ascending, self.query.get())
        for tab, name, count in zip(self.tabs, FILTERS, self.view.counts):
            tab.text = f"{name}  {count}"
            tab.kind = "light" if name == self.status else "plain"
            tab.draw()
        self.direction.text = "↑" if self.ascending else "↓"
        self.direction.draw()
        self.sort_button.text = f"{self.order}  ▾"
        self.sort_button.draw()
        self.stats.refresh(self.view)
        self.table.show(self.view.rows, self.order, self.ascending,
                        bool(self.journal.rows), reset, reveal)

    def edit(self, item=None):
        if not self.grab_current():
            ItemForm(self, item, self.reload)

    def close(self):
        try:
            storage.save_state({"filter": self.status, "sort": self.order, "ascending": self.ascending,
                                "geometry": self.geometry(), "scale": theme.SCALE})
        except OSError as exc:
            messagebox.showwarning("无法保存窗口设置", str(exc), parent=self)
        self.destroy()


def launch():
    theme.enable_dpi()
    try:
        database.init_db()
    except (sqlite3.Error, OSError) as exc:
        messagebox.showerror("无法打开物有时", f"{database.DB_PATH}\n{exc}")
        return
    App().mainloop()
