"""领域模型。金额以十进制运算，只在数据库边界与旧版 REAL 互转。"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP

ZERO = Decimal(0)
CENT = Decimal("0.01")


def money(value: Decimal) -> str:
    return f"¥{value.quantize(CENT, rounding=ROUND_HALF_UP):,.2f}"


def parse_amount(text: str, label: str, previous: Decimal | None = None) -> Decimal:
    text = text.strip()
    if not re.fullmatch(r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)", text):
        raise ValueError(f"{label}请填写非负金额，例如 128.50")
    amount = Decimal(text)
    if amount != previous and amount.as_tuple().exponent < -2:
        raise ValueError(f"{label}最多保留两位小数")
    if amount >= 10**12 and amount != previous:
        raise ValueError(f"{label}需小于一万亿元")
    return amount


def check_date(text: str, label: str) -> date:
    try:
        day = date.fromisoformat(text)
    except ValueError:
        raise ValueError(f"请选择有效的{label}") from None
    if day > date.today():
        raise ValueError(f"{label}不能晚于今天")
    return day


@dataclass
class AdditionalEntry:
    id: int | None = None
    item_id: int | None = None
    name: str = ""
    type: str = "支出"
    amount: Decimal = ZERO
    date: str = ""
    created_at: str = ""

    def __post_init__(self):
        self.amount = Decimal(str(self.amount))


@dataclass
class Item:
    id: int | None = None
    name: str = ""
    image_type: str = "default"
    price: Decimal = ZERO
    buy_date: str = ""
    retire_date: str = ""
    notes: str = ""
    created_at: str = ""
    additional_entries: list[AdditionalEntry] = field(default_factory=list)

    def __post_init__(self):
        self.price = Decimal(str(self.price))
        self.retire_date = self.retire_date or ""
        self.notes = self.notes or ""

    def validate(self):
        if not self.name.strip():
            raise ValueError("请填写物品名称")
        if not self.price.is_finite() or self.price < 0:
            raise ValueError("购买价格必须是非负金额")
        buy = check_date(self.buy_date, "购买日期")
        if self.is_retired and check_date(self.retire_date, "退役日期") < buy:
            raise ValueError("退役日期不能早于购买日期")
        for i, entry in enumerate(self.additional_entries, 1):
            if not entry.name.strip():
                raise ValueError(f"请填写第 {i} 笔附加项的名称")
            if entry.type not in ("收入", "支出"):
                raise ValueError(f"第 {i} 笔附加项类型无效")
            if not entry.amount.is_finite() or entry.amount < 0:
                raise ValueError(f"第 {i} 笔附加项金额必须是非负数")
            check_date(entry.date, f"第 {i} 笔附加项日期")

    @property
    def net_cost(self) -> Decimal:
        return sum((e.amount if e.type == "支出" else -e.amount
                    for e in self.additional_entries), self.price)

    def days_on(self, today: date) -> int:
        if not self.buy_date:
            return 1
        end = date.fromisoformat(self.retire_date) if self.is_retired else today
        return max((end - date.fromisoformat(self.buy_date)).days, 1)

    def target_date(self, target: Decimal, today: date) -> date:
        """净成本不变时，实际日均首次不高于目标的日期，已经达标则返回今天。"""
        if self.is_retired:
            raise ValueError("退役物品的日均成本已固定")
        if not target.is_finite() or target <= 0:
            raise ValueError("目标日均成本需大于 0 元")
        days = (self.net_cost / target).to_integral_value(rounding=ROUND_CEILING)
        if days <= self.days_on(today):
            return today
        buy = date.fromisoformat(self.buy_date)
        if days > (date.max - buy).days:
            raise ValueError("达到目标所需时间超出日期范围")
        return buy + timedelta(days=int(days))

    @property
    def days_used(self) -> int:
        return self.days_on(date.today())

    @property
    def daily_cost(self) -> Decimal:
        return self.net_cost / self.days_used

    @property
    def is_retired(self) -> bool:
        return bool(self.retire_date)
