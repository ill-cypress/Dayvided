"""与 Tk 无关的列表快照、筛选、统计和导出。"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from operator import attrgetter
from typing import TextIO

from dayvided.models import Item, ZERO, money

SORT_KEYS = {
    "购买时间": "item.buy_date",
    "购买价格": "item.price",
    "使用天数": "days",
    "日均成本": "daily",
    "净成本": "net",
    "物品名称": "item.name",
}
FILTERS = ("全部", "现役", "退役")


@dataclass(frozen=True)
class Row:
    item: Item
    days: int
    net: Decimal
    daily: Decimal
    search_text: str

    @classmethod
    def of(cls, item: Item, today: date) -> Row:
        terms = [item.name, item.notes, item.image_type, item.buy_date]
        terms.extend(e.name for e in item.additional_entries)
        days, net = item.days_on(today), item.net_cost
        return cls(item, days, net, net / days, "\n".join(terms).casefold())


@dataclass
class View:
    rows: list[Row]
    counts: tuple[int, int, int]
    assets: Decimal
    daily: Decimal


class Journal:
    def __init__(self, items: list[Item], today: date | None = None):
        self.today = today or date.today()
        self.rows = [Row.of(item, self.today) for item in items]

    def select(self, status="全部", sort="购买时间", ascending=True, query="") -> View:
        words = query.casefold().split()
        matches = self.rows
        if words:
            matches = [r for r in matches if all(w in r.search_text for w in words)]
        retired = sum(r.item.is_retired for r in matches)
        counts = (len(matches), len(matches) - retired, retired)
        if status != "全部":
            matches = [r for r in matches if r.item.is_retired == (status == "退役")]
        rows = sorted(matches, key=attrgetter(SORT_KEYS[sort]), reverse=not ascending)
        assets = sum((r.item.price for r in rows if not r.item.is_retired), ZERO)
        return View(rows, counts, assets, sum((r.daily for r in rows), ZERO))


def _cell(text: str) -> str:
    # 防止表格软件将用户输入当作公式执行。
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) else text


def write_csv(stream: TextIO, rows: list[Row]):
    writer = csv.writer(stream)
    writer.writerow(["物品名称", "图标", "状态", "购买日期", "退役日期", "使用天数",
                     "购买价格", "附加支出", "附加收入", "净成本", "日均成本", "备注", "附加项明细"])
    for row in rows:
        it = row.item
        entries = it.additional_entries
        expense = sum((e.amount for e in entries if e.type == "支出"), ZERO)
        income = sum((e.amount for e in entries if e.type == "收入"), ZERO)
        detail = "\n".join(f"{e.date} {e.type} {e.amount} {e.name}" for e in entries)
        writer.writerow([_cell(it.name), _cell(it.image_type), "退役" if it.is_retired else "现役",
                         it.buy_date, it.retire_date, row.days, it.price, expense, income,
                         row.net, money(row.daily)[1:].replace(",", ""), _cell(it.notes), _cell(detail)])
