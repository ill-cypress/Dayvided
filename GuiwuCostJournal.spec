# -*- mode: python ; coding: utf-8 -*-
a = Analysis(
    ['guiwu/__main__.py'],
    pathex=[SPECPATH],
    datas=[('guiwu/assets', 'guiwu/assets')],
    excludes=['customtkinter', 'tkcalendar'],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='GuiwuCostJournal',
    icon='guiwu/assets/guiwu_icon.ico',
    upx=False,
    console=False,
)
