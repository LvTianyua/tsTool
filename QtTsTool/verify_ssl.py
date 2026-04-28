# coding: utf-8
import os
EXE_DIR = r"D:/tstool/QtTsTool/QtTsTool/x64/Debug"
for name in ["libssl-1_1-x64.dll", "libcrypto-1_1-x64.dll"]:
    p = os.path.join(EXE_DIR, name)
    if os.path.isfile(p):
        print(f"OK  {name}  ({os.path.getsize(p)//1024} KB)")
    else:
        print(f"MISSING  {name}")
