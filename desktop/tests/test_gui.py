"""需要桌面的交互回归测试。没有可用显示器时仅跳过本模块。"""
import tkinter as tk
from datetime import date
from types import SimpleNamespace
from unittest.mock import patch

from dayvided import database as db
from dayvided.components.item_form import ItemForm
from dayvided.components.theme import enable_dpi, px
from dayvided.gui import App
from dayvided.journal import Journal
from dayvided.models import Item
from tests.test_journal import TempLedger, sample


class WindowTest(TempLedger):
    @classmethod
    def setUpClass(cls):
        enable_dpi()
        try:
            root = tk.Tk()
        except tk.TclError as e:
            from unittest import SkipTest
            raise SkipTest(str(e))
        root.withdraw()
        root.destroy()

    def setUp(self):
        super().setUp()
        self.errors = []
        self.app = App()
        self.app.report_callback_exception = lambda *e: self.errors.append(e)
        self.addCleanup(self.app.destroy)
        self.app.update()

    def tearDown(self):
        self.assertFalse(self.errors, self.errors)

    def editor(self, item=None):
        form = ItemForm(self.app, item, self.app.reload)
        self.app.update()
        return form

    def open_menu(self, button):
        button.invoke()
        self.app.update()
        self.assertTrue(button.expanded)
        menu = self.app.grab_current()
        self.assertIsNotNone(menu)
        return menu

    def test_sort_menu_keyboard_and_focus(self):
        app = self.app
        app.field.entry.focus_force()
        app.query.set("镜头")
        app.update()
        menu = self.open_menu(app.sort_button)
        self.assertEqual(menu.items[menu.selected].hint, "升序")
        menu.event_generate("<Escape>")
        app.update()
        self.assertEqual(app.query.get(), "镜头")
        self.assertFalse(app.sort_button.expanded)
        self.assertIs(app.focus_get(), app.field.entry)
        menu = self.open_menu(app.sort_button)
        for key in ("Home", "Down", "Return"):
            menu.event_generate(f"<{key}>")
        app.update()
        self.assertEqual(app.order, "购买价格")
        self.assertTrue(app.ascending)
        menu = self.open_menu(app.sort_button)
        y = menu.tops[menu.selected] + menu.step//2
        for event in ("Motion", "ButtonPress-1", "ButtonRelease-1"):
            menu.panel.event_generate(f"<{event}>", x=px(55), y=y)
        self.assertFalse(app.ascending)
        self.assertIsNone(app.grab_current())

    def test_data_menu_dispatch_and_dismiss(self):
        app = self.app
        app.focus_force()
        app.update()
        with patch.object(app, "export") as export:
            menu = self.open_menu(app.data_button)
            csv = next(i for i, row in enumerate(menu.items) if row.hint == "CSV")
            y = menu.tops[csv] + menu.step//2
            menu.panel.event_generate("<ButtonPress-1>", x=px(70), y=y)
            menu.panel.event_generate("<ButtonRelease-1>", x=-20, y=y)
            export.assert_not_called()
            self.assertIsNone(app.grab_current())
            menu = self.open_menu(app.data_button)
            for event in ("ButtonPress-1", "ButtonRelease-1"):
                menu.panel.event_generate(f"<{event}>", x=px(70), y=y)
            export.assert_called_once_with(False)
            self.assertIsNone(app.grab_current())
        with patch.object(app, "reload") as reload:
            menu = self.open_menu(app.data_button)
            menu.event_generate("<F5>")
            reload.assert_called_once_with()
            self.assertFalse(app.data_button.expanded)

    def test_entry_switch_and_compact_form(self):
        f = self.editor()
        f.focus_force()
        f.geometry(f"{px(564)}x{px(360)}")
        f.name.set("镜头")
        f.price.set("100")
        f.add()
        row = f.rows[0]
        row.name.set("配件")
        row.amount.set("20")
        self.app.update()
        self.assertEqual(row.remove_button.winfo_width(), px(32))
        self.assertIn("120.00", f.preview["text"])
        switch = row.switch
        switch.event_generate("<Button-1>", x=px(76), y=px(15))
        self.app.update()
        self.assertIn("80.00", f.preview["text"])
        switch.event_generate("<MouseWheel>", delta=120)
        self.assertEqual(row.kind.get(), "收入")
        switch.event_generate("<Left>")
        self.assertEqual(row.kind.get(), "支出")
        switch.event_generate("<space>")
        f.retire_switch.invoke()
        self.assertTrue(f.collect().is_retired)
        f.save()
        self.assertEqual(db.get_all_items()[0].additional_entries[0].type, "收入")

    def test_invalid_amount_scrolls_to_first_error(self):
        f = self.editor()
        f.focus_force()
        f.geometry(f"{px(564)}x{px(360)}")
        f.name.set("镜头")
        f.price.set("100")
        for _ in range(8):
            f.add()
            f.rows[-1].name.set("配件")
        self.app.update()
        before = f.canvas.yview()[0]
        f.save()
        self.app.update()
        field = f.rows[0].amount_field
        self.assertIs(f.focus_get(), field.entry)
        self.assertFalse(field.hint.winfo_ismapped())
        self.assertLess(f.canvas.yview()[0], before)
        top = field.winfo_rooty() - f.canvas.winfo_rooty()
        self.assertGreaterEqual(top, 0)
        self.assertLessEqual(top + field.winfo_height(), f.canvas.winfo_height())
        # 手动滚走后再保存，同一个输入框不会再次触发 FocusIn。
        f.canvas.yview_moveto(1)
        self.app.update()
        f.save()
        self.app.update()
        self.assertEqual(field.winfo_rooty() - f.canvas.winfo_rooty(), top)
        self.assertFalse(db.get_all_items())
        f.destroy()

    def test_brand_and_bundled_license(self):
        self.assertEqual(self.app.title(), "物有时 · Dayvided")
        self.app.about()
        self.app.update()
        dialog = self.app.grab_current()
        self.assertEqual(dialog.title(), "关于物有时")
        text = next(widget for panel in dialog.winfo_children()
                    for widget in panel.winfo_children() if isinstance(widget, tk.Text))
        self.assertIn("Version 3, 29 June 2007", text.get("1.0", "end"))
        dialog.destroy()

    def test_add_edit_delete(self):
        f = self.editor()
        f.name.set("镜头")
        f.price.set(".")
        f.save()
        self.assertEqual(db.get_all_items(), [])
        f.price.set("0")
        f.buy.select(date(2020, 2, 2))
        f.retired.set(True)
        f._retirement()
        f.retire.select(date(2020, 2, 1))
        f.save()
        self.assertEqual(db.get_all_items(), [])
        f.retire.select(date(2020, 2, 3))
        f.add()
        row = f.rows[0]
        row.name.set("转卖")
        row.kind.set("收入")
        row.amount.set("3.14")
        self.assertIn("-3.14", f.preview["text"])
        f.save()
        self.app.update()
        item = self.app.view.rows[0].item
        self.assertTrue(item.is_retired)
        f = self.editor(item)
        self.assertEqual(f.price.get(), "0.00")
        f.remove(f.rows[0])
        f.retired.set(False)
        f._retirement()
        f.save()
        item = db.get_all_items()[0]
        self.assertFalse(item.is_retired)
        self.assertEqual(item.additional_entries, [])
        f = self.editor(item)
        with patch("tkinter.messagebox.askyesno", return_value=False):
            f.delete()
        self.assertEqual(db.get_item(item.id), item)
        with patch("tkinter.messagebox.askyesno", return_value=True):
            f.delete()
        self.assertFalse(self.app.view.rows)

    def test_nested_modals_and_long_form(self):
        f = self.editor()
        f.buy.select(date(2020, 2, 2))
        f.buy.open()
        calendar = f.grab_current()
        calendar.move(12)
        calendar.move(-1)
        self.assertEqual(calendar.current, date(2021, 1, 1))
        calendar.choose(date(2021, 1, 3))
        self.assertIs(f.grab_current(), f)
        f.pick_icon()
        picker = f.grab_current()
        picker.choose("相机", f.set_icon)
        self.assertIs(f.grab_current(), f)
        self.assertEqual(f.image_type, "相机")
        for _ in range(10):
            f.add()
        self.app.update()
        self.assertGreater(f.canvas.yview()[0], 0)
        with patch("tkinter.messagebox.askyesno", return_value=True):
            f.cancel()
        self.assertIsNone(self.app.grab_current())
        self.assertEqual(db.get_all_items(), [])

    def test_large_view_and_header_click(self):
        app = self.app
        app.geometry(f"{px(620)}x{px(445)}")
        app.update()
        app.journal = Journal([Item(name=f"物品 {i}", price=i, id=i) for i in range(2000)])
        with patch.object(db, "get_all_items", side_effect=AssertionError("unexpected read")):
            app.refresh()
            table = app.table
            self.assertLess(len(table.find_all()), 200)
            table.scroll(5000)
            self.assertEqual(table.offset+table.page, 2000)
            table._key(SimpleNamespace(keysym="Home"))
            self.assertEqual(table.offset, 0)
            for x, name in [(px(20), "物品名称"), (px(78), "购买时间"), (table.anchors[4], "日均成本")]:
                event = SimpleNamespace(x=x, y=10)
                table._click(event)
                table._release(event)
                self.assertEqual(app.order, name)
            app.query.set("物品 1999")
            self.assertEqual(len(app.view.rows), 1)
            app.filter_by("退役")
            self.assertFalse(app.view.rows)
            app.empty_action()
            self.assertEqual(len(app.view.rows), 2000)

    def test_failed_save_preserves_draft(self):
        f = self.editor()
        f.name.set("未保存")
        f.price.set("12")
        with patch.object(db, "add_item", side_effect=OSError("失败")), patch("tkinter.messagebox.showerror"):
            f.save()
        self.assertTrue(f.winfo_exists())
        self.assertEqual(f.collect().name, "未保存")
        f.destroy()

    def test_row_click_and_focus(self):
        db.add_item(sample())
        self.app.reload()
        table = self.app.table
        event = SimpleNamespace(x=px(24), y=table.header+10)
        table._click(event)
        table._release(event)
        self.app.update()
        form = self.app.grab_current()
        self.assertEqual(form.collect(), db.get_item(1))
        form.goal.invoke()
        goal = self.app.grab_current()
        goal.value.set("500")
        self.assertEqual(goal.result["text"], "已达到目标")
        goal.destroy()
        form.cancel()
