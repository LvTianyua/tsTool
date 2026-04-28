# coding: utf-8
import os
exe = r"D:/tstool/QtTsTool/QtTsTool/x64/Debug/QtTsTool.exe"
size = os.path.getsize(exe)
print(f"EXE: {exe}")
print(f"Size: {size:,} bytes ({size//1024} KB)")
