# coding: utf-8
import os, subprocess, shutil

QT_BIN  = r"C:/Qt5.15.2/5.15.2/msvc2019_64/bin"
EXE_DIR = r"D:/tstool/QtTsTool/QtTsTool/x64/Debug"
EXE     = os.path.join(EXE_DIR, "QtTsTool.exe")

# 1. Try windeployqt
windeployqt = os.path.join(QT_BIN, "windeployqt.exe")
if os.path.isfile(windeployqt):
    print("Running windeployqt...")
    ret = subprocess.call([windeployqt, "--no-translations", EXE])
    print("windeployqt returned:", ret)
else:
    print("windeployqt not found at", windeployqt)

# 2. Check if SSL DLLs are now present
for name in ["libssl-1_1-x64.dll", "libcrypto-1_1-x64.dll",
             "libssl-1_1.dll",     "libcrypto-1_1.dll"]:
    p = os.path.join(EXE_DIR, name)
    if os.path.isfile(p):
        print(f"  OK: {name}")
    else:
        print(f"  MISSING: {name}")
