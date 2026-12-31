# 物有时 · Dayvided

记录购买、维修和转卖，看看一件物品每天实际花了多少钱。Windows 和 HarmonyOS 两端均离线记账，通过文件手动转移完整账本。

| 平台 | 当前状态 |
| --- | --- |
| [Windows](desktop/) | 可从源码运行或自行打包，已通过桌面测试 |
| [HarmonyOS](harmonyos/) | 已在 nova 12 Pro 上完成调试签名和基础功能验证，安装需自行编译签名 |

![物有时主界面，使用演示数据](docs/overview.png)

## 两端互传

1. 在持有最新数据的一端，打开「数据管理」，选择导出跨端账本或完整账本（JSON）。
2. 将生成的 `*.dayvided.json` 文件传到另一台设备。文件含明文个人数据，请妥善保管。
3. 在另一端的「数据管理」中选择导入，核对物品和收支笔数。确认后**整本替换**，两端独立修改的内容不会自动合并。空账本也会替换全部记录。

Windows 会在数据目录中创建「物有时_导入前」数据库备份。手机可在「数据管理」中恢复最近一次导入前的账本。卸载手机应用前请导出文件。CSV 只用于查看筛选结果，`.db` 用于桌面端本机备份。详见[交换格式](shared/schema/README.md)。

## Windows 桌面版

从源码获取项目后，可按下方「开发与验证」运行或打包。打包后双击 `dist\Dayvided.exe` 即可运行。更新后沿用原有数据库和窗口设置。可在「数据管理」里备份完整账本。

- **查找物品**　按名称、图标类别、购买日期、备注或附加项名称搜索。多个关键词用空格分隔，全部匹配才会显示。可再按现役或退役筛选。
- **排序**　点击对应列名，或从排序菜单选择购买时间、购买价格、使用天数、日均成本、净成本、物品名称。再次点击切换升降序。
- **记账**　点击物品行编辑。用「记一笔」添加附加项，直接点「支出」或「收入」切换类型，底部会同步更新成本。打开「已退役」开关可指定停止计时的日期。日期选择器支持按年或月翻页。
- **试算**　编辑现役且净成本为正的物品时，点「日均试算」输入目标金额。在净成本不变的前提下，程序按未舍入的日均成本推算达标日期。目标仅用于本次试算。
- **导出**　「导出当前清单」生成的 CSV 保留当前搜索、筛选与排序，包含附加项明细。CSV 适合用 Excel 查看。迁移或恢复数据请用「备份完整账本」生成的 `.db` 文件。

| 快捷键 | 功能 |
| --- | --- |
| Ctrl + N | 添加物品 |
| Ctrl + F | 聚焦搜索框 |
| Esc | 清空搜索，或关闭当前弹窗 |
| F5 | 重新读取账本 |
| ↑ / ↓、Enter | 在排序或数据管理菜单中移动、确认选项 |
| ← / → | 聚焦附加项类型时选择支出或收入 |
| ↑ / ↓、Page Up / Page Down、Home / End | 在清单中移动 |
| Enter | 从搜索框进入清单，或打开选中的物品 |
| Ctrl + S | 保存编辑 |

## 计算规则

- 净成本 = 购买价格 + 附加支出 − 附加收入。收入超过投入时，净成本可以为负。
- 使用天数 = 退役日期（现役取今天）减去购买日期，最少按 1 天计算。程序运行跨日时会自动更新。
- 单件日均成本 = 净成本 ÷ 使用天数。日均总成本先累加筛选结果中每件物品的日均成本，最后显示到分，包含退役物品。
- 现役总资产只统计当前结果中现役物品的购买价格，不扣除附加收入。物品数量统计当前结果中的全部物品。

新录入的金额支持零元及最多两位小数。旧版已存的更高精度金额原样载入。计算使用十进制，显示金额按四舍五入保留两位。SQLite 仍使用旧表的 REAL 字段，便于两个版本读取。

## Windows 数据位置和恢复

| 启动方式 | 默认数据目录 |
| --- | --- |
| 打包版 | `%USERPROFILE%\.Dayvided` |
| 源码版 | 仓库根目录（`desktop/` 的上一级，沿用原位置） |
| 设置了环境变量 `DAYVIDED_DATA_DIR` | 指定目录，优先级最高 |

新建账本使用 `dayvided.db`，`.window_state.json` 记录窗口位置、大小、缩放及筛选排序。源码和打包程序的账本默认各自独立，不会自动合并数据。

**旧版兼容**　未创建新账本时，程序会沿用同目录的 `guiwu.db`，打包版也会识别 `%USERPROFILE%\.GuiwuCostJournal\guiwu.db`。旧环境变量 `GUIWU_DATA_DIR` 仍可使用。两端均可导入旧版 `*.guiwu.json`。

**恢复备份**　通过「数据管理 → 打开数据目录」定位当前账本，退出所有物有时窗口。先把当前数据库另存保留，再将备份复制到该目录并沿用当前数据库文件名。重新启动核对记录。备份与 CSV 都包含个人信息，请妥善保管。

## 鸿蒙手机版

原生 ArkTS / ArkUI 工程位于 [harmonyos/](harmonyos/)。在 nova 12 Pro（HarmonyOS 7）上已验证新增与编辑物品、附加收支中的收入抵扣、筛选、从 Windows 导入完整账本及重启后读取数据。

底部导航可切换「首页」和「设置」。在「设置」中可选择跟随系统、浅色或深色，管理账本、查看版本或前往 GitHub 反馈问题。公开反馈时请勿附上账本或包含个人信息的截图。

用 DevEco Studio 直接打开 `harmonyos/`，等待同步并按提示配置 SDK，选择 `entry` 模块。工程暂以 API 20 为目标、API 12 为最低版本。调试时在 Project Structure 的 Signing Configs 中配置本地签名，再选择设备运行。签名材料和包含凭据的本地配置不可提交。

进一步测试时，建议在独立的测试账本中检查日历、退役、试算、导入取消和备份恢复。可将手机导出的账本传回独立的 Windows 测试数据目录，核对收支和统计。

## 开发与验证

建议使用带 Tcl/Tk 的 Python 3.13。以下命令在项目根目录的 PowerShell 运行。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r desktop\requirements.txt
Push-Location desktop
..\.venv\Scripts\python.exe -m dayvided
Pop-Location
```

运行测试和打包。测试使用临时数据库，在没有可用桌面时跳过窗口测试。跨端测试建议使用 Node.js 24 或更新版本。Node 直接运行去除类型标注后的核心代码，并用内存 SQLite 和文件接口模拟测试读写，不包含 ArkUI 渲染或系统 API 验证。

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s desktop\tests -t desktop -v
node --test harmonyos/tests/*.test.mjs
.\.venv\Scripts\python.exe -m pip install -r desktop\requirements-build.txt
.\.venv\Scripts\python.exe -m PyInstaller desktop\Dayvided.spec
```

### 代码结构

| 模块 | 职责 |
| --- | --- |
| `desktop/dayvided/` | Windows 界面、计算模型、SQLite、CSV、备份与跨端文件 |
| `harmonyos/entry/src/main/ets/model/` | 鸿蒙的金额、日期、筛选、排序、试算与交换格式校验 |
| `harmonyos/entry/src/main/ets/data/` | 手机 RDB 读写、导入事务与系统文件选择 |
| `harmonyos/entry/src/main/ets/pages/`、`components/` | ArkUI 首页、详情、编辑、数据管理、设置和关于 |
| `shared/` | 两端通用图标源文件、账本规范 |
| `tools/generate_icons.py` | 在 24 单位网格上生成物品图标、默认图标和桌面控件图标 |

列表加载只执行两次 SELECT，筛选和排序不访问数据库。编辑时保留原始记录，保存前在同一事务内检查其他窗口是否已改动它。发生冲突后请先保留自己的修改内容，再关闭编辑框并按 F5 读取最新数据。

图标 PNG 已随项目提供。调整图标时运行 `python tools/generate_icons.py --preview`，检查 `build/check/sheet.png` 的效果，再执行 `python tools/sync_resources.py` 更新鸿蒙资源和图标映射。

## 参与贡献

欢迎提交 [Issue](https://github.com/ill-cypress/Dayvided/issues) 或从个人 Fork 发起 Pull Request。请说明修改内容和验证方式，涉及界面时请使用演示数据截图。请勿提交个人账本、导出文件或签名材料。

## 开源许可

Copyright © 2026 ill-cypress 和物有时贡献者。

物有时（Dayvided）采用 [GNU 通用公共许可证第 3 版](LICENSE)（`GPL-3.0-only`）。你可以依照该许可证使用、修改和再分发本项目。软件按现状提供，不附带任何担保。第三方依赖及素材适用各自的许可证。
