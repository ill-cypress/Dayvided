"""SQLite 持久化。每次读取使用同一快照，写操作包含物品及其全部附加项。"""
from __future__ import annotations

import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime
from pathlib import Path

from dayvided.config import DB_PATH
from dayvided.models import AdditionalEntry, Item


@contextmanager
def _session(write=False):
    with closing(sqlite3.connect(DB_PATH, timeout=2)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        with db:
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(DB_PATH)) as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS items (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT    NOT NULL,
            image_type  TEXT    NOT NULL DEFAULT 'default',
            price       REAL    NOT NULL,
            buy_date    TEXT    NOT NULL,
            retire_date TEXT    DEFAULT '',
            notes       TEXT    DEFAULT '',
            created_at  TEXT    DEFAULT (datetime('now','localtime'))
        );

        CREATE TABLE IF NOT EXISTS additional_entries (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id     INTEGER NOT NULL,
            name        TEXT    NOT NULL,
            type        TEXT    NOT NULL CHECK(type IN ('收入','支出')),
            amount      REAL    NOT NULL,
            date        TEXT    NOT NULL,
            created_at  TEXT    DEFAULT (datetime('now','localtime')),
            FOREIGN KEY (item_id) REFERENCES items(id) ON DELETE CASCADE
        );

        CREATE INDEX IF NOT EXISTS entries_by_item ON additional_entries(item_id);
        """)


def get_all_items() -> list[Item]:
    with _session() as db:
        items = {r["id"]: Item(**r) for r in db.execute(
            "SELECT * FROM items ORDER BY created_at DESC, id DESC"
        )}
        for row in db.execute("SELECT * FROM additional_entries ORDER BY id"):
            parent = items.get(row["item_id"])
            if parent is not None:
                parent.additional_entries.append(AdditionalEntry(**row))
        return list(items.values())


def _read(db, item_id: int) -> Item | None:
    row = db.execute("SELECT * FROM items WHERE id=?", (item_id,)).fetchone()
    if row is None:
        return None
    entries = db.execute(
        "SELECT * FROM additional_entries WHERE item_id=? ORDER BY id", (item_id,)
    )
    return Item(**row, additional_entries=[AdditionalEntry(**e) for e in entries])


def get_item(item_id: int) -> Item | None:
    with _session() as db:
        return _read(db, item_id)


def _check_current(db, item_id, original):
    current = _read(db, item_id)
    if current is None or (original is not None and current != original):
        raise ValueError("这件物品已经在其他窗口修改或删除，请关闭编辑框并按 F5 刷新。")
    return current


def _fields(item):
    return (item.name, item.image_type, str(item.price), item.buy_date, item.retire_date, item.notes)


def _sync_entries(db, item_id, entries, previous):
    # 保留旧行的 id 和创建时间，也避免误改另一件物品的附加项。
    remaining = {e.id for e in previous}
    for entry in entries:
        fields = (entry.name, entry.type, str(entry.amount), entry.date)
        if entry.id is None:
            db.execute(
                "INSERT INTO additional_entries (name,type,amount,date,item_id) VALUES (?,?,?,?,?)",
                (*fields, item_id),
            )
        else:
            if entry.id not in remaining:
                raise ValueError("附加项已经发生变化，请重新加载。")
            remaining.remove(entry.id)
            db.execute(
                "UPDATE additional_entries SET name=?,type=?,amount=?,date=? WHERE id=?",
                (*fields, entry.id),
            )
    db.executemany("DELETE FROM additional_entries WHERE id=?", [(key,) for key in remaining])


def add_item(item: Item) -> int:
    item.validate()
    with _session(write=True) as db:
        item_id = db.execute(
            "INSERT INTO items (name,image_type,price,buy_date,retire_date,notes) VALUES (?,?,?,?,?,?)",
            _fields(item),
        ).lastrowid
        _sync_entries(db, item_id, item.additional_entries, [])
        return item_id


def update_item(item: Item, original: Item | None = None):
    item.validate()
    with _session(write=True) as db:
        current = _check_current(db, item.id, original)
        db.execute(
            "UPDATE items SET name=?,image_type=?,price=?,buy_date=?,retire_date=?,notes=? WHERE id=?",
            (*_fields(item), item.id),
        )
        _sync_entries(db, item.id, item.additional_entries, current.additional_entries)


def delete_item(item_id: int, original: Item | None = None):
    with _session(write=True) as db:
        _check_current(db, item_id, original)
        db.execute("DELETE FROM items WHERE id=?", (item_id,))


def backup(path: Path):
    if path.resolve() == DB_PATH.resolve():
        raise ValueError("请选择其他备份位置。")
    with closing(sqlite3.connect(DB_PATH)) as source, closing(sqlite3.connect(path)) as target:
        source.backup(target)
        if target.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise sqlite3.DatabaseError("备份完整性校验失败")


def replace_all(items: list[Item]) -> Path:
    """锁定写入后先备份，再以同一事务导入已预览的账本。"""
    for item in items:
        item.validate()
    path = DB_PATH.with_name(f"物有时_导入前_{datetime.now():%Y%m%d_%H%M%S_%f}.db")
    with _session(write=True) as db:
        path.touch(exist_ok=False)
        backup(path)
        db.execute("DELETE FROM items")
        for item in items:
            db.execute(
                "INSERT INTO items (id,name,image_type,price,buy_date,retire_date,notes,created_at)"
                " VALUES (?,?,?,?,?,?,?,?)", (item.id, *_fields(item), item.created_at))
            db.executemany(
                "INSERT INTO additional_entries (id,item_id,name,type,amount,date,created_at)"
                " VALUES (?,?,?,?,?,?,?)",
                [(e.id, item.id, e.name, e.type, str(e.amount), e.date, e.created_at)
                 for e in item.additional_entries])
    return path
