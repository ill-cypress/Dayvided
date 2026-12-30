import json
import shutil
import sqlite3
import subprocess
from datetime import date
from decimal import Decimal
from pathlib import Path
from unittest import skipUnless
from unittest.mock import patch

from dayvided import config, database as db, storage, transfer
from dayvided.journal import Journal
from dayvided.models import Item, money
from tests.test_journal import TempLedger, sample


class TransferTest(TempLedger):
    def setUp(self):
        super().setUp()
        it = sample()
        it.notes = '中文与 "引号"\n第二行 📷'
        db.add_item(it)
        db.add_item(Item(name="旧设备", price=Decimal("1.005"), buy_date="2021-05-01",
                         retire_date="2021-05-02"))
        self.before = db.get_all_items()
        self.path = self.folder / "test.dayvided.json"
        transfer.export(self.path)

    def test_legacy_book_and_storage_location(self):
        data = json.loads(self.path.read_bytes())
        self.assertEqual(data["format"], "dayvided")
        data["format"] = "guiwu"
        self.assertEqual(transfer.decode(json.dumps(data).encode()), self.before)
        legacy = self.folder / ".GuiwuCostJournal"
        legacy.mkdir()
        (legacy / "guiwu.db").touch()
        with patch.dict("os.environ", {"DAYVIDED_DATA_DIR": "", "GUIWU_DATA_DIR": ""}), \
                patch.object(config.sys, "frozen", True, create=True), patch.object(Path, "home", return_value=self.folder):
            self.assertEqual(config._ledger_path(config._data_dir()), legacy / "guiwu.db")
            current = self.folder / ".Dayvided"
            current.mkdir()
            (current / "dayvided.db").touch()
            self.assertEqual(config._ledger_path(config._data_dir()), current / "dayvided.db")

    def test_replace_has_backup_preserves_ids_and_does_not_duplicate(self):
        incoming = transfer.preview(self.path)
        self.assertEqual(incoming, self.before)
        db.delete_item(incoming[0].id)
        old = db.get_all_items()
        backup = db.replace_all(incoming)
        with patch.object(db, "DB_PATH", backup):
            self.assertEqual(db.get_all_items(), old)
        db.replace_all(incoming)
        self.assertEqual(db.get_all_items(), self.before)
        with self.assertRaises(ValueError):
            transfer.export(storage.STATE_PATH)

    def test_invalid_data_rejected_before_replace(self):
        for key, value in [("price", "NaN"), ("price", "1e8"), ("name", None),
                           ("buy_date", "2021-02-29"), ("id", True), ("id", 2**53)]:
            data = json.loads(self.path.read_bytes())
            data["items"][0][key] = value
            with self.assertRaises(ValueError):
                transfer.decode(json.dumps(data).encode())
        for raw in [b'{}', b'null', b'\xff', b'{"format":"dayvided","version":2,"items":[]}',
                    self.path.read_bytes().replace(b'"item_id":1', b'"item_id":99')]:
            with self.assertRaises(ValueError):
                transfer.decode(raw)
        self.assertEqual(db.get_all_items(), self.before)

    def test_backup_or_insert_failure_does_not_change_book(self):
        with patch.object(db, "backup", side_effect=OSError("磁盘已满")), self.assertRaises(OSError):
            db.replace_all([])
        with self.assertRaises(sqlite3.IntegrityError):
            db.replace_all([self.before[0], self.before[0]])
        self.assertEqual(db.get_all_items(), self.before)

    @skipUnless(shutil.which("node"), "需要 Node.js 24+")
    def test_desktop_phone_desktop(self):
        script = Path(__file__).resolve().parents[2]/"harmonyos/tests/roundtrip.mjs"
        returned = self.folder / "from-phone.json"
        result = subprocess.run(["node", script, self.path, returned], check=True, capture_output=True)
        incoming = transfer.preview(returned)
        self.assertEqual(incoming, self.before)
        view = Journal(self.before, date(2024, 3, 1)).select()
        self.assertEqual(json.loads(result.stdout),
                         [money(view.assets), money(view.daily),
                          [[row.item.id, row.days, money(row.net), money(row.daily)] for row in view.rows]])
        db.replace_all(incoming)
        self.assertEqual(db.get_all_items(), self.before)
