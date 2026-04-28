# coding: utf-8
import os

search_dirs = [
    r"C:/Qt5.15.2/5.15.2/msvc2019_64/bin",
    r"C:/Qt5.15.2/5.15.2/msvc2019/bin",
    r"C:/Qt5.15.2",
]

for d in search_dirs:
    if not os.path.isdir(d):
        continue
    for f in os.listdir(d):
        if "ssl" in f.lower() or "crypto" in f.lower() or "eay" in f.lower():
            print(os.path.join(d, f))
