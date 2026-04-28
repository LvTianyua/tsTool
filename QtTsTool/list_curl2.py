# coding: utf-8
import os

base = r"D:/drwbackup/main/library/curl"

for root, dirs, files in os.walk(base):
    for f in files:
        full = os.path.join(root, f)
        size = os.path.getsize(full)
        print(f"{full}  ({size//1024} KB)")
