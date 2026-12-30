"""物有时 v1 跨端账本。文件中的金额使用十进制文本，导入前完整校验。"""
from __future__ import annotations

import json
import re
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path

from dayvided import database, storage
from dayvided.models import AdditionalEntry, Item

LIMIT = 16 * 1024 * 1024


def _record(data, fields, ids):
    if not isinstance(data, dict) or data.keys() != fields:
        raise ValueError("账本字段缺失或不匹配")
    key = data["id"]
    if type(key) is not int or not 0 < key < 2**53 or key in ids:
        raise ValueError("记录编号无效或重复")
    ids.add(key)
    for field in fields - {"id", "item_id", "additional_entries"}:
        text = data[field]
        if not isinstance(text, str) or "\0" in text:
            raise ValueError(f"{field} 必须是文本")
        text.encode("utf-8")
        if field in {"date", "buy_date", "retire_date"} and not (
            field == "retire_date" and not text
        ) and not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
            raise ValueError("日期格式应为 YYYY-MM-DD")
        if field in {"price", "amount"}:
            if not re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,18})?", text):
                raise ValueError("金额格式错误或超出跨端范围")
            if Decimal(str(float(text))) != Decimal(text):
                raise ValueError("金额精度超出桌面数据库的保存能力")


def decode(raw: bytes) -> list[Item]:
    if len(raw) > LIMIT:
        raise ValueError("账本超过 16 MiB")
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except (RecursionError, UnicodeError, ValueError) as exc:
        raise ValueError("无法读取 UTF-8 JSON 账本") from exc
    if (not isinstance(data, dict) or data.keys() != {"format", "version", "items"}
            or data["format"] not in ("dayvided", "guiwu") or type(data["version"]) is not int
            or data["version"] != 1 or not isinstance(data["items"], list)):
        raise ValueError("仅支持物有时 v1 完整账本")
    items, item_ids, entry_ids = [], set(), set()
    for row in data["items"]:
        _record(row, set(Item.__dataclass_fields__), item_ids)
        compact = json.dumps(row, ensure_ascii=False, separators=(",", ":"))
        if len(compact.encode("utf-16-le")) > 600000:
            raise ValueError("单件物品的明细过长")
        if not isinstance(row["additional_entries"], list):
            raise ValueError("收支明细应为数组")
        entries = []
        for entry in row.pop("additional_entries"):
            _record(entry, set(AdditionalEntry.__dataclass_fields__), entry_ids)
            if type(entry["item_id"]) is not int or entry["item_id"] != row["id"]:
                raise ValueError("收支所属物品不匹配")
            entries.append(AdditionalEntry(**entry))
        item = Item(**row, additional_entries=entries)
        item.validate()
        items.append(item)
    return items


def encode(items: list[Item]) -> bytes:
    data = dict(format="dayvided", version=1, items=[asdict(item) for item in items])
    raw = json.dumps(data, ensure_ascii=False, default=lambda x: format(x, "f"),
                     separators=(",", ":")).encode("utf-8")
    decode(raw)
    return raw


def export(path: Path):
    if path.suffix.lower() != ".json" or path.resolve() == storage.STATE_PATH.resolve():
        raise ValueError("请选择其他 JSON 文件")
    raw = encode(database.get_all_items())
    with storage.atomic_target(path) as temp:
        temp.write_bytes(raw)


def preview(path: Path) -> list[Item]:
    with path.open("rb") as stream:
        return decode(stream.read(LIMIT + 1))
