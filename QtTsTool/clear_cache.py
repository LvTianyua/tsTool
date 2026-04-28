# coding: utf-8
import shutil, os

qt_cache = r"D:/tstool/QtTsTool/QtTsTool/x64/Debug/qt"
if os.path.isdir(qt_cache):
    shutil.rmtree(qt_cache)
    print("Removed Qt MSBuild cache:", qt_cache)
else:
    print("Cache dir not found (already clean)")
