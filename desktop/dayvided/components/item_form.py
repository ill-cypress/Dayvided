"""编辑器使用独立草稿，只有保存成功后才刷新账本。"""
from __future__ import annotations

import sqlite3
import tkinter as tk
from dataclasses import replace
from datetime import date
from tkinter import messagebox, ttk

from dayvided import database
from dayvided.components.date_picker import DatePicker
from dayvided.components.theme import (
    BG, BORDER, GREEN, INK, LINE, MUTED, RED, TEXT, TINT, WHITE, Button, Dialog,
    Field, font, frame, label, px, rounded,
)
from dayvided.config import DEFAULT_ICON, ICON_MAP
from dayvided.models import AdditionalEntry, Item, money, parse_amount


def amount_text(value):
    """旧版允许两位以上的小数，打开表单时不截断这些金额。"""
    return format(value, "f") if value.as_tuple().exponent < -2 else f"{value:.2f}"


class FieldError(ValueError):
    def __init__(self, message, widget):
        super().__init__(message)
        self.widget = widget


def read_amount(field, title, previous):
    try:
        return parse_amount(field.var.get(), title, previous)
    except ValueError as exc:
        raise FieldError(str(exc), field.entry) from exc


class IconPicker(Dialog):
    def __init__(self, parent, current, command):
        super().__init__(parent, "选择物品图标")
        head = frame(self)
        head.pack(fill="x", padx=px(18), pady=(px(12), 0))
        label(head, "选择图标", 18, bold=True).pack(side="left")
        Button(head, "恢复默认图标", lambda: self.choose(DEFAULT_ICON, command),
               116, 34, "plain", 13).pack(side="right")
        grid = frame(self)
        grid.pack(expand=True, fill="both", padx=px(12), pady=px(12))
        for index, name in enumerate(ICON_MAP):
            row, column = divmod(index, 6)
            grid.rowconfigure(row, weight=1, uniform="r")
            grid.columnconfigure(column, weight=1, uniform="c")
            button = Button(grid, name,
                            lambda t=name: self.choose(t, command), 84, 74,
                            "light" if current == name else "plain", 13, self.art.icon(name, 30, GREEN))
            button.grid(row=row, column=column, sticky="nsew", padx=2, pady=2)
        self.show(590, 510)

    def choose(self, name, command):
        self.destroy()
        command(name)


class CostGoal(Dialog):
    def __init__(self, parent, item):
        super().__init__(parent, "日均成本试算")
        self.item = item
        body = frame(self)
        body.pack(fill="both", expand=True, padx=px(22), pady=px(18))
        label(body, "想把日均成本降到多少？", 18, bold=True).pack(anchor="w")
        label(body, f"当前 {money(item.daily_cost)} / 天，按净成本保持不变计算。", 13, MUTED).pack(
            anchor="w", pady=(px(6), px(14)))
        self.value = tk.StringVar(self)
        field = Field(body, self.value, hint="目标金额（元 / 天）")
        field.pack(fill="x")
        self.result = label(body, "", 15, GREEN, True)
        self.result.pack(anchor="w", pady=px(16))
        self.trace = self.value.trace_add("write", self.calculate)
        self.show(410, 196)
        field.entry.focus_set()

    def calculate(self, *_):
        today = date.today()
        try:
            goal = parse_amount(self.value.get(), "目标日均成本")
            end = self.item.target_date(goal, today)
        except ValueError as exc:
            self.result.configure(text=str(exc) if self.value.get() else "", fg=RED)
            return
        days = (end-today).days
        text = f"还需 {days:,} 天，预计 {end} 达标" if days else "已达到目标"
        self.result.configure(text=text, fg=GREEN)

    def destroy(self):
        self.value.trace_remove("write", self.trace)
        super().destroy()


class RetirementSwitch(Button):
    def __init__(self, parent, variable, command):
        self.variable = variable
        super().__init__(parent, "已退役", command, 98, 24)

    def invoke(self, event=None):
        self.variable.set(not self.variable.get())
        self.command()
        return "break"

    def draw(self, event=None):
        if self.winfo_width() < 3:
            return
        self.delete("all")
        enabled = self.variable.get()
        y = self.winfo_height()/2
        edge = GREEN if self.focus_get() is self or self.hover else ""
        rounded(self, 1, y-px(9), px(34), y+px(9), px(18), GREEN if enabled else BORDER, edge)
        x, r = px(25 if enabled else 10), px(6.5)
        self.create_oval(x-r, y-r, x+r, y+r, fill=WHITE, outline="")
        self.create_text(px(41), y, text=self.text, anchor="w", font=font(13, True), fill=TEXT)


class EntryKind(tk.Canvas):
    """两个选项始终可见，滚轮只用于滚动表单。"""
    choices = ("支出", "收入")

    def __init__(self, parent, variable):
        super().__init__(parent, width=px(104), height=px(38), bg=WHITE, bd=0,
                         highlightthickness=0, takefocus=1, cursor="hand2")
        self.variable = variable
        self.hover = None
        self.trace = variable.trace_add("write", self.draw)
        for event in ("<Configure>", "<FocusIn>", "<FocusOut>"):
            self.bind(event, self.draw)
        self.bind("<Motion>", self._hover)
        self.bind("<Leave>", self._hover)
        self.bind("<Button-1>", self._click)
        self.bind("<Left>", lambda _: self._choose(0))
        self.bind("<Right>", lambda _: self._choose(1))
        for key in ("space", "Return"):
            self.bind(f"<{key}>", lambda _: self._choose(int(self.variable.get() == "支出")))

    def destroy(self):
        self.variable.trace_remove("write", self.trace)
        super().destroy()

    def _hover(self, event):
        index = None if event.type == tk.EventType.Leave else int(event.x >= self.winfo_width()/2)
        if self.hover != index:
            self.hover = index
            self.draw()

    def _click(self, event):
        self.focus_set()
        self._choose(int(event.x >= self.winfo_width()/2))

    def _choose(self, index):
        if self.variable.get() != self.choices[index]:
            self.variable.set(self.choices[index])
        return "break"

    def draw(self, *_):
        w, h = self.winfo_width(), self.winfo_height()
        if w < px(40):
            return
        self.delete("all")
        edge = GREEN if self.focus_get() is self else LINE
        rounded(self, 1, 1, w-1, h-1, px(9), BG, edge)
        for i, name in enumerate(self.choices):
            selected = name == self.variable.get()
            x = w/2*i
            color = MUTED
            if selected or self.hover == i:
                fill, color = ("#FCE8D8", "#994915") if i == 0 else ("#D5F2E8", GREEN)
                rounded(self, x+px(3), px(4), x+w/2-px(3), h-px(4), px(7),
                        fill if selected else WHITE)
            self.create_text(x+w/4, h/2, text=name, font=font(13, selected), fill=color)


class EntryRow(tk.Frame):
    def __init__(self, form, original):
        super().__init__(form.entries, bg=WHITE)
        self.original = original or AdditionalEntry()
        self.name = tk.StringVar(self, self.original.name)
        self.amount = tk.StringVar(self, amount_text(original.amount) if original else "")
        self.kind = tk.StringVar(self, self.original.type)
        self.field = Field(self, self.name, width=80, hint="如维修、转卖")
        self.field.pack(side="left", fill="x", expand=True)
        self.switch = EntryKind(self, self.kind)
        self.switch.pack(side="left", padx=px(7))
        self.amount_field = Field(self, self.amount, width=102, hint="金额（元）")
        self.amount_field.pack(side="left")
        self.date = DatePicker(self, self.original.date, form.update_preview, 126)
        self.date.pack(side="left", padx=px(7))
        self.remove_button = Button(self, "×", lambda: form.remove(self), 32, 34, "danger", 20)
        self.remove_button.pack(side="right")
        self.traces = [(v, v.trace_add("write", form.update_preview))
                       for v in (self.name, self.amount, self.kind)]

    def destroy(self):
        for var, token in self.traces:
            var.trace_remove("write", token)
        super().destroy()

    def collect(self, index):
        if not self.name.get().strip():
            raise FieldError(f"请填写第 {index} 笔附加项的名称", self.field.entry)
        amount = read_amount(self.amount_field, f"第 {index} 笔附加项", self.original.amount)
        return replace(self.original, name=self.name.get().strip(), type=self.kind.get(),
                       amount=amount, date=self.date.value)


class ItemForm(Dialog):
    def __init__(self, master, item: Item | None, on_change):
        super().__init__(master, "编辑物品" if item else "添加物品")
        self.original = item or Item()
        self.on_change = on_change
        self.rows = []
        self.name = tk.StringVar(self, self.original.name)
        self.price = tk.StringVar(self, amount_text(item.price) if item else "")
        self.notes = tk.StringVar(self, self.original.notes)
        self.retired = tk.BooleanVar(self, self.original.is_retired)
        self.image_type = self.original.image_type
        self.attempted = False
        self._footer()
        self._body()
        self._initial = self._snapshot()
        self.protocol("WM_DELETE_WINDOW", self.cancel)
        self.bind("<Escape>", self.cancel)
        self.bind("<Control-s>", self.save)
        self.bind("<MouseWheel>", self._wheel)
        self.bind("<FocusIn>", lambda event: self._ensure_visible(event.widget), add="+")
        self.update_preview()
        self.show(620, 622, resizable=True)
        self.minsize(px(564), px(360))
        self.name_field.entry.focus_set()

    def _footer(self):
        footer = frame(self)
        footer.pack(side="bottom", fill="x", padx=px(24), pady=px(16))
        if self.original.id is not None:
            Button(footer, "删除物品", self.delete, 88, 38, "danger").pack(side="left")
        Button(footer, "保存", self.save, 110, 38, "primary").pack(side="right")
        Button(footer, "取消", self.cancel, 84, 38).pack(side="right", padx=px(10))
        strip = frame(self, TINT)
        strip.pack(side="bottom", fill="x")
        self.goal = Button(strip, "日均试算  ›", lambda: CostGoal(self, self.collect()),
                           102, 34, "outline", 13)
        self.preview = label(strip, "", 14, GREEN, True)
        self.preview.pack(side="left", padx=(px(24), px(6)), pady=px(12), fill="x", expand=True)

    def _body(self):
        area = frame(self)
        area.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(area, bg=WHITE, bd=0, highlightthickness=0)
        scrollbar = ttk.Scrollbar(area, command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set, yscrollincrement=px(12))
        self.canvas.pack(side="left", fill="both", expand=True)
        self.body = frame(self.canvas)
        window = self.canvas.create_window(0, 0, window=self.body, anchor="nw")

        def resize(_):
            self.canvas.itemconfigure(window, width=self.canvas.winfo_width())
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))
            if self.body.winfo_reqheight() > self.canvas.winfo_height():
                scrollbar.pack(side="right", fill="y")
            else:
                scrollbar.pack_forget()
                self.canvas.yview_moveto(0)

        self.canvas.bind("<Configure>", resize)
        self.body.bind("<Configure>", resize)
        main = frame(self.body)
        main.pack(fill="x", padx=px(24), pady=px(20))
        label(main, self.title(), 21, bold=True).pack(anchor="w")
        top = frame(main)
        top.pack(fill="x", pady=(px(16), 0))
        self.icon = Button(top, "", self.pick_icon, 102, 68, "light", 12)
        self.icon.pack(side="left", padx=(0, px(15)))
        self.set_icon(self.image_type)
        label(top, "物品名称", 13, TEXT, True).pack(anchor="w")
        self.name_field = Field(top, self.name, hint="给物品起个名字")
        self.name_field.pack(fill="x", pady=(px(6), 0))

        fields = frame(main)
        fields.pack(fill="x", pady=px(14))
        for i in range(3):
            fields.columnconfigure(i, weight=1, uniform="cols")
        for i, title in enumerate(("购买价格（元）", "购买日期")):
            label(fields, title, 13, TEXT, True).grid(row=0, column=i, sticky="w", pady=px(5))
        self.retire_switch = RetirementSwitch(fields, self.retired, self._retirement)
        self.retire_switch.grid(row=0, column=2, sticky="w")
        self.price_field = Field(fields, self.price, hint="0.00")
        self.price_field.grid(row=1, column=0, sticky="ew", padx=(0, px(10)))
        self.buy = DatePicker(fields, self.original.buy_date, self.update_preview)
        self.buy.grid(row=1, column=1, sticky="ew", padx=(0, px(10)))
        self.retire = DatePicker(fields, self.original.retire_date, self.update_preview)
        self.retire.grid(row=1, column=2, sticky="ew")
        self.active = label(fields, "持续计算至今天", 13, MUTED)
        self.active.grid(row=1, column=2, sticky="w", padx=px(6))
        self._retirement()
        label(main, "备注", 13, TEXT, True).pack(anchor="w")
        Field(main, self.notes, hint="选填").pack(fill="x", pady=(px(6), px(18)))
        frame(main, LINE, height=1).pack(fill="x")
        head = frame(main)
        head.pack(fill="x", pady=(px(12), px(8)))
        label(head, "附加项", 16, INK, True).pack(side="left")
        Button(head, "＋ 记一笔", self.add, 104, 34, "light").pack(side="right")
        self.entries = frame(main)
        self.entries.pack(fill="x")
        self.empty = label(self.entries, "在这里记录配件、维修等支出，或转卖、退款等收入。", 13, MUTED)
        self.empty.pack(anchor="w", pady=px(8))
        for entry in self.original.additional_entries:
            self.add(entry)
        self.traces = [(v, v.trace_add("write", self.update_preview)) for v in (self.price, self.name)]

    def destroy(self):
        for var, token in self.traces:
            var.trace_remove("write", token)
        super().destroy()

    def _wheel(self, event):
        if self.body.winfo_height() > self.canvas.winfo_height():
            self.canvas.yview_scroll(-3 if event.delta > 0 else 3, "units")
        return "break"

    def _ensure_visible(self, widget):
        # Tk 也向祖先容器发送 FocusIn，只需要滚动到实际获得焦点的控件。
        if widget is not self.focus_get() or not str(widget).startswith(str(self.body) + "."):
            return
        if isinstance(widget.master, Field):
            widget = widget.master
        y = widget.winfo_rooty() - self.body.winfo_rooty() - self.canvas.canvasy(0)
        bottom = y+widget.winfo_height()-self.canvas.winfo_height()
        if y < 0 or bottom > 0:
            steps = int((y if y < 0 else bottom) / px(12))
            self.canvas.yview_scroll(steps + (-1 if y < 0 else 1), "units")

    def _retirement(self):
        self.retire_switch.draw()
        if self.retired.get():
            self.active.grid_remove()
            self.retire.grid()
        else:
            self.retire.grid_remove()
            self.active.grid()
        self.update_preview()

    def pick_icon(self):
        IconPicker(self, self.image_type, self.set_icon)

    def set_icon(self, name):
        self.image_type = name
        self.icon.image = self.art.icon(name, 30, GREEN)
        self.icon.text = (name if name in ICON_MAP else "选择图标") + " ▾"
        self.icon.draw()

    def add(self, entry=None):
        self.empty.pack_forget()
        row = EntryRow(self, entry)
        row.pack(fill="x", pady=px(3))
        self.rows.append(row)
        if entry is None:
            self.update_idletasks()
            self.canvas.yview_moveto(1)
            row.field.entry.focus_set()
            self.update_preview()

    def remove(self, row):
        self.rows.remove(row)
        row.destroy()
        if not self.rows:
            self.empty.pack(anchor="w", pady=px(8))
        self.update_preview()

    def _snapshot(self):
        return (self.name.get(), self.price.get(), self.image_type, self.notes.get(),
                self.buy.value, self.retired.get(), self.retire.value,
                [(r.name.get(), r.amount.get(), r.kind.get(), r.date.value) for r in self.rows])

    def collect(self):
        if not self.name.get().strip():
            raise FieldError("请填写物品名称", self.name_field.entry)
        price = read_amount(self.price_field, "购买价格", self.original.price)
        item = replace(self.original, name=self.name.get().strip(), price=price,
                       image_type=self.image_type, buy_date=self.buy.value,
                       retire_date=self.retire.value if self.retired.get() else "",
                       notes=self.notes.get().strip(),
                       additional_entries=[r.collect(i) for i, r in enumerate(self.rows, 1)])
        item.validate()
        return item

    def update_preview(self, *_):
        try:
            item = self.collect()
        except ValueError as exc:
            self.goal.pack_forget()
            self.preview.configure(text=str(exc), fg=RED if self.attempted else TEXT)
            return
        if not item.is_retired and item.net_cost > 0:
            self.goal.pack(side="right", before=self.preview, padx=(0, px(18)))
        else:
            self.goal.pack_forget()
        self.preview.configure(text=f"使用 {item.days_used} 天   ·   净成本 {money(item.net_cost)}"
                                    f"   ·   日均 {money(item.daily_cost)}", fg=GREEN)

    def save(self, event=None):
        self.attempted = True
        try:
            draft = self.collect()
        except ValueError as exc:
            self.update_preview()
            if isinstance(exc, FieldError):
                target = exc.widget
            elif self.retired.get() and self.retire.value < self.buy.value:
                target = self.retire
            else:
                return
            target.focus_set()
            self._ensure_visible(target)
            return
        try:
            key = draft.id
            if key is None:
                key = database.add_item(draft)
            else:
                database.update_item(draft, self.original)
        except (sqlite3.Error, ValueError, OSError) as exc:
            messagebox.showerror("保存失败", str(exc), parent=self)
            return
        self.destroy()
        self.on_change(key)

    def cancel(self, event=None):
        if self._snapshot() == self._initial or messagebox.askyesno(
            "放弃修改", "有尚未保存的内容，确定放弃吗？", parent=self, default="no"
        ):
            self.destroy()

    def delete(self):
        if not messagebox.askyesno("删除物品", f"确定删除「{self.original.name}」及其所有附加项吗？"
                                   "\n删除后无法撤销。", parent=self, default="no", icon="warning"):
            return
        try:
            database.delete_item(self.original.id, self.original)
        except (sqlite3.Error, ValueError, OSError) as exc:
            messagebox.showerror("删除失败", str(exc), parent=self)
            return
        self.destroy()
        self.on_change(None)
