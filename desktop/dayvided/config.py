"""常量配置：数据库路径、图标枚举列表、窗口默认设置等。"""
from __future__ import annotations
import os
import sys
from pathlib import Path


def _resource_dir() -> Path:
    """桌面源码和打包程序都从 shared/assets 读取资源。"""
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "shared"
    return Path(__file__).resolve().parents[2] / "shared"


def _data_dir() -> Path:
    """返回可写数据根目录：开发时为项目根目录，打包后为用户目录 ~/.Dayvided。"""
    configured = os.getenv("DAYVIDED_DATA_DIR") or os.getenv("GUIWU_DATA_DIR")
    if configured:
        return Path(configured).expanduser().resolve()
    if getattr(sys, "frozen", False):
        p = Path.home() / ".Dayvided"
        legacy = Path.home() / ".GuiwuCostJournal"
        if not (p / "dayvided.db").exists() and (legacy / "guiwu.db").is_file():
            return legacy
    else:
        p = Path(__file__).resolve().parents[2]
    return p


def _ledger_path(folder: Path) -> Path:
    current = folder / "dayvided.db"
    legacy = folder / "guiwu.db"
    return legacy if not current.exists() and legacy.is_file() else current


PROJECT_ROOT = _data_dir()
DB_PATH = _ledger_path(PROJECT_ROOT)
ICONS_DIR = _resource_dir() / "assets" / "icons"
ASSETS_DIR = _resource_dir() / "assets"
LICENSE_PATH = _resource_dir().parent / "LICENSE"
APP_ICON = "dayvided_icon.ico"
DEFAULT_ICON = "default"

# 中文分类 → 英文图标文件名（不含 .png）
ICON_MAP = {
    "主机": "desktop",
    "显示器": "monitor",
    "硬盘": "HDD",
    "手机": "phone",
    "平板": "tablet",
    "笔记本电脑": "laptop",
    "键盘": "keyboard",
    "鼠标": "wireless_mouse",
    "充电器": "charger",
    "数据线": "data_cable",
    "拓展坞": "docking_station",
    "路由器": "router",
    "蓝牙耳机": "bluetooth_earphone",
    "头戴耳机": "over_ear_headphones",
    "U盘": "USB_flash_drive",
    "麦克风": "microphone",
    "摄像头": "webcam",
    "音响": "speaker",
    "投影仪": "projecter",
    "游戏机": "game_console",
    "手柄": "gamepad",
    "智能手表": "watch",
    "无人机": "drone",
    "打印机": "printer",
    "移动电源": "power_bank",
    "相机": "camera",
    "镜头": "camera_lens",
    "闪光灯": "flash",
    "台灯": "lamp",
    "电视": "TV",
}

WINDOW_WIDTH = 1024
WINDOW_HEIGHT = 760
WINDOW_TITLE = "物有时"
