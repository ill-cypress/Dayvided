import csv
import sqlite3
import tempfile
import unittest
from contextlib import closing
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from dayvided import database as db, storage
from dayvided.journal import Journal, SORT_KEYS
from dayvided.models import Item, AdditionalEntry, money, parse_amount


def sample():
    return Item(name="Camera", price=100, image_type="相机", buy_date="2020-02-27", notes="黑色",
                additional_entries=[
                    AdditionalEntry(name="电池", amount=19.95, date="2020-02-28"),
                    AdditionalEntry(name="退款", type="收入", amount=10.05, date="2020-02-29")
                ])


class ModelTest(unittest.TestCase):
    def test_target_date_uses_unrounded_cost_and_elapsed_days(self):
        today = date(2024, 2, 28)
        item = Item(name="镜头", buy_date=today.isoformat(), price=10.01)
        self.assertEqual(item.target_date(Decimal(5), today), date(2024, 3, 2))
        self.assertEqual(item.target_date(Decimal(11), today), today)
        with self.assertRaises(ValueError):
            item.target_date(Decimal(0), today)
        with self.assertRaises(ValueError):
            replace(item, retire_date="2024-02-29").target_date(Decimal(5), today)

    def test_cost_and_leap_year(self):
        item = sample()
        self.assertEqual(item.net_cost, Decimal("109.90"))
        self.assertEqual(item.days_on(date(2020, 3, 1)), 3)
        item.retire_date = "2020-02-29"
        self.assertEqual(item.days_used, 2)
        self.assertEqual(money(item.daily_cost), "¥54.95")
        item.retire_date = item.buy_date
        self.assertEqual(item.days_used, 1)

    def test_money_and_zero(self):
        for text in (".", "-1", "", "1a2", "1.2.3", "nan", "inf", "12.345", "1e5", "1000000000000"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_amount(text, "金额")
        self.assertEqual(parse_amount("0", "价格"), 0)
        self.assertEqual(parse_amount(".50", "价格"), Decimal("0.5"))
        self.assertEqual(money(Decimal("1.005")), "¥1.01")
        self.assertEqual(parse_amount("1.005", "", Decimal("1.005")), Decimal("1.005"))

    def test_validation(self):
        invalid = ["2000-02-31", (date.today()+timedelta(days=1)).isoformat(), ""]
        for day in invalid:
            with self.assertRaises(ValueError):
                replace(sample(), buy_date=day).validate()
        with self.assertRaises(ValueError):
            replace(sample(), retire_date="2019-12-30").validate()
        item = sample()
        item.additional_entries[0].name = " "
        with self.assertRaises(ValueError):
            item.validate()

    def test_view_filters_and_total_before_rounding(self):
        live = sample()
        retired = Item(name="手机", price=6, buy_date="2020-01-01", retire_date="2020-01-07")
        journal = Journal([live, retired], date(2020, 3, 1))
        view = journal.select()
        self.assertEqual(view.counts, (2, 1, 1))
        self.assertEqual(view.assets, 100)
        self.assertEqual(view.daily, live.net_cost / 3 + 1)
        self.assertEqual(journal.select("退役").assets, 0)
        self.assertEqual(journal.select("现役").rows[0].item, live)
        self.assertEqual(journal.select(query="CAmera 黑色 相机 电池").counts, (1, 1, 0))
        self.assertEqual(journal.select(query="其他").rows, [])
        for key in SORT_KEYS:
            self.assertEqual(journal.select(sort=key, ascending=False).rows,
                             journal.select(sort=key).rows[::-1])


class TempLedger(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        for module, attr, name in [(db, "DB_PATH", "test.db"), (storage, "STATE_PATH", "state.json")]:
            context = patch.object(module, attr, self.folder/name)
            context.start()
            self.addCleanup(context.stop)
        db.init_db()


class StorageTest(TempLedger):
    def test_crud_preserves_entry_identity(self):
        key = db.add_item(sample())
        before = db.get_item(key)
        after = replace(before, price=0, additional_entries=[before.additional_entries[1]])
        db.update_item(after, before)
        self.assertEqual(db.get_all_items(), [after])
        self.assertEqual(db.get_item(key).net_cost, Decimal("-10.05"))
        db.delete_item(key, after)
        self.assertIsNone(db.get_item(key))
        with closing(sqlite3.connect(db.DB_PATH)) as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM additional_entries").fetchone()[0], 0)

    def test_foreign_entry_rolls_back_every_change(self):
        a = db.add_item(sample())
        b = db.add_item(sample())
        before = db.get_all_items()
        draft = replace(db.get_item(a), name="新名称")
        draft.additional_entries[0].name = "被改过"
        draft.additional_entries.append(db.get_item(b).additional_entries[0])
        with self.assertRaises(ValueError):
            db.update_item(draft)
        self.assertEqual(db.get_all_items(), before)

    def test_stale_save_and_delete(self):
        key = db.add_item(sample())
        stale = db.get_item(key)
        db.update_item(replace(stale, name="新名称"))
        with self.assertRaises(ValueError):
            db.update_item(stale, stale)
        with self.assertRaises(ValueError):
            db.delete_item(key, stale)
        self.assertEqual(db.get_item(key).name, "新名称")

    def test_two_selects(self):
        for _ in range(15):
            db.add_item(sample())
        statements = []
        connect = sqlite3.connect

        def trace(*args, **kw):
            conn = connect(*args, **kw)
            conn.set_trace_callback(statements.append)
            return conn

        with patch.object(sqlite3, "connect", trace):
            self.assertEqual(len(db.get_all_items()), 15)
        self.assertEqual(sum(s.startswith("SELECT") for s in statements), 2)

    def test_backup_roundtrip_and_atomic_failure(self):
        db.add_item(sample())
        before = db.get_all_items()
        dest = self.folder / "backup.db"
        storage.export(dest)
        db.delete_item(before[0].id)
        with patch.object(db, "backup", side_effect=OSError("空间不足")), self.assertRaises(OSError):
            storage.export(dest)
        with patch.object(db, "DB_PATH", dest):
            db.init_db()
            self.assertEqual(db.get_all_items(), before)
        with self.assertRaises(ValueError):
            storage.export(db.DB_PATH)

    def test_csv_safe_excel_and_scope(self):
        journal = Journal([replace(sample(), name="=1+1", notes="a,b\nc"), Item(name="其他")])
        dest = self.folder / "清单.csv"
        storage.export(dest, journal.select(query="相机").rows)
        with dest.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["物品名称"], "'=1+1")
        self.assertEqual(rows[0]["备注"], "a,b\nc")
        self.assertIn("退款", rows[0]["附加项明细"])

    def test_window_state(self):
        for broken in ["{", "null", '{"sort": [], "geometry": "bad", "scale": {}}']:
            storage.STATE_PATH.write_text(broken)
            state = storage.load_state()
            self.assertEqual(state["sort"], "购买时间")
            self.assertTrue(storage.geometry(state, 1920, 1080, 1).startswith("1024x760"))
        state = dict(geometry="783x941+16+24", filter="现役", sort="日均成本", ascending=False, scale=1)
        storage.save_state(state)
        self.assertEqual(storage.load_state(), state)
        self.assertEqual(storage.geometry(state, 2560, 1600, 1.5), "1174x1412+16+24")
