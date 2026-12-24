# PyInstaller recipe for the Windows build. Run from the project folder:  pyinstaller packaging/windows/7daymealplanner.spec
import os
from PyInstaller.utils.hooks import collect_data_files, copy_metadata
root = os.path.abspath('.')
app = os.path.join(root, 'app')
a = Analysis([os.path.join(app, 'main.py')], pathex=[app],
             datas=[(os.path.join(app, 'meals.txt'), '.'), (os.path.join(app, 'icon.png'), '.')] + collect_data_files('certifi') + copy_metadata('certifi'),   # the second one is its license
             hiddenimports=['PyQt5.sip', 'certifi'],
             excludes=['tkinter', 'PyQt5.QtTest', 'PyQt5.QtQml', 'PyQt5.QtQuick', 'PyQt5.QtSql', 'PyQt5.QtNetwork'])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='7DayMealPlanner', console=False,
          icon=os.path.join(root, 'packaging', 'windows', '7daymealplanner.ico'))
coll = COLLECT(exe, a.binaries, a.datas, name='7DayMealPlanner')
