# coding: utf-8
import os

EXE_DIR = r"D:/tstool/QtTsTool/QtTsTool/x64/Debug"
QT_BIN  = r"C:/Qt5.15.2/5.15.2/msvc2019_64"

print("=== tls plugins in exe dir ===")
tls_dir = os.path.join(EXE_DIR, "tls")
if os.path.isdir(tls_dir):
    for f in os.listdir(tls_dir): print(" ", f)
else:
    print("  (no tls folder)")

print("\n=== tls plugins in Qt install ===")
for root, dirs, files in os.walk(QT_BIN):
    for f in files:
        if "tls" in f.lower() or "schannel" in f.lower() or "openssl" in f.lower():
            print(" ", os.path.join(root, f))

print("\n=== bearer plugins in exe dir ===")
bearer_dir = os.path.join(EXE_DIR, "bearer")
if os.path.isdir(bearer_dir):
    for f in os.listdir(bearer_dir): print(" ", f)
