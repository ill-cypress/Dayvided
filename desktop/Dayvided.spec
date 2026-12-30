# -*- mode: python ; coding: utf-8 -*-
a = Analysis(
    ['dayvided/__main__.py'],
    pathex=[SPECPATH],
    datas=[('../shared/assets', 'shared/assets'), ('../LICENSE', '.')],
    excludes=['customtkinter', 'tkcalendar'],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='Dayvided',
    icon='../shared/assets/dayvided_icon.ico',
    upx=False,
    console=False,
)
