"""窗口状态和用户主动导出的文件。先写同目录临时文件，成功后再替换。"""
from __future__ import annotations

import json
import os
import re
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile

from dayvided import database
from dayvided.config import PROJECT_ROOT, WINDOW_HEIGHT, WINDOW_WIDTH
from dayvided.journal import FILTERS, SORT_KEYS, write_csv

STATE_PATH = PROJECT_ROOT / ".window_state.json"


@contextmanager
def atomic_target(path: Path):
    with NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
    try:
        yield temp
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def export(path: Path, rows=None):
    suffix = ".db" if rows is None else ".csv"
    if path.suffix.lower() != suffix:
        raise ValueError(f"请选择 {suffix} 文件。")
    if path.resolve() in (database.DB_PATH.resolve(), STATE_PATH.resolve()):
        raise ValueError("不能覆盖正在使用的账本或设置。")
    with atomic_target(path) as temp:
        if rows is None:
            database.backup(temp)
        else:
            with temp.open("w", encoding="utf-8-sig", newline="") as f:
                write_csv(f, rows)


def load_state():
    try:
        data = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    return {
        "filter": data.get("filter") if data.get("filter") in FILTERS else FILTERS[0],
        "sort": data.get("sort") if data.get("sort") in tuple(SORT_KEYS) else "购买时间",
        "ascending": data.get("ascending") is not False,
        "geometry": str(data.get("geometry", "")),
        "scale": data.get("scale", 1),
    }


def geometry(state, sw, sh, scale):
    match = re.fullmatch(r"(\d{1,5})x(\d{1,5})([+-]\d{1,6})([+-]\d{1,6})", state["geometry"])
    old_scale = state["scale"]
    if type(old_scale) not in (float, int) or not 0.75 <= old_scale <= 6:
        old_scale = 1
    if match:
        w, h, x, y = map(int, match.groups())
        w, h = round(w*scale/old_scale), round(h*scale/old_scale)
    else:
        w, h = round(WINDOW_WIDTH*scale), round(WINDOW_HEIGHT*scale)
        x, y = (sw-w)//2, (sh-h)//2
    w = min(max(w, round(620*scale)), sw-round(20*scale))
    h = min(max(h, round(445*scale)), sh-round(90*scale))
    x = max(0, min(x, sw-w-round(16*scale)))
    y = max(0, min(y, sh-h-round(82*scale)))
    return f"{w}x{h}+{x}+{y}"


def save_state(state):
    with atomic_target(STATE_PATH) as path:
        path.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
