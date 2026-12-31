"""只读日期选择器，支持六周月份、跨年切换和回到今天。"""
import calendar
import tkinter as tk
from datetime import date

from dayvided.components.theme import (
    GREEN, INK, MUTED, TINT, WHITE, Button, Dialog, font, frame, label, px,
)


class DatePicker(Button):
    def __init__(self, parent, value, command, width=142):
        self.value = value or date.today().isoformat()
        self.changed = command
        super().__init__(parent, self.value, self.open, width, 38, size=13, symbol="calendar")

    def open(self):
        Calendar(self, date.fromisoformat(self.value), self.select)

    def select(self, day):
        self.value = day.isoformat()
        self.text = self.value
        self.draw()
        self.changed()


class Calendar(Dialog):
    def __init__(self, parent, selected, command):
        super().__init__(parent, "选择日期")
        self.selected, self.command = selected, command
        self.current = selected.replace(day=1)
        nav = frame(self)
        nav.pack(fill="x", padx=px(12), pady=px(12))
        for char, months in (("«", -12), ("‹", -1), ("»", 12), ("›", 1)):
            Button(nav, char, lambda m=months: self.move(m), 36, 32, "plain", 19).pack(
                side="left" if months < 0 else "right")
        self.title_label = label(nav, "", 16, bold=True)
        self.title_label.pack(expand=True)
        grid = frame(self)
        grid.pack(fill="both", expand=True, padx=px(16))
        for i, text in enumerate("一二三四五六日"):
            grid.columnconfigure(i, weight=1, uniform="week")
            label(grid, text, 13, MUTED).grid(row=0, column=i)
        self.buttons = []
        for i in range(42):
            row = i//7+1
            grid.rowconfigure(row, weight=1, uniform="days")
            btn = tk.Button(grid, font=font(14), bd=0, relief="flat", highlightthickness=0,
                            command=lambda cell=i: self.choose_cell(cell),
                            activebackground=TINT, activeforeground=GREEN, disabledforeground="#BCCACA")
            btn.grid(row=row, column=i%7, sticky="nsew", padx=1, pady=1)
            self.buttons.append(btn)
        Button(self, "今天", lambda: self.choose(date.today()), kind="light").pack(pady=px(10))
        self.move(0)
        self.show(330, 382)

    def move(self, months):
        year, month = divmod(self.current.year*12+self.current.month-1+months, 12)
        if year < 1 or year > 9999:
            return
        start = date(year, month+1, 1)
        today = date.today()
        if start > today and months > 0:
            return
        self.current = start
        self.title_label.configure(text=f"{year} 年 {month+1} 月")
        days = calendar.monthrange(year, month+1)[1]
        for i, btn in enumerate(self.buttons):
            day = i - start.weekday()+1
            if day < 1 or day > days:
                btn.configure(state="disabled", text="", bg=WHITE, cursor="")
                continue
            d = start.replace(day=day)
            chosen = d == self.selected
            btn.configure(text=str(day), fg=WHITE if chosen else GREEN if d == today else INK,
                          bg=GREEN if chosen else TINT if d == today else WHITE,
                          cursor="" if d > today else "hand2", state="disabled" if d > today else "normal")

    def choose_cell(self, cell):
        self.choose(self.current.replace(day=cell-self.current.weekday()+1))

    def choose(self, day):
        self.destroy()
        self.command(day)
