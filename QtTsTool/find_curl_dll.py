# coding: utf-8
import os

# Check for libcurl dll anywhere in drwbackup
for root, dirs, files in os.walk(r"D:/drwbackup"):
    for f in files:
        if "curl" in f.lower() and f.endswith(".dll"):
            print(os.path.join(root, f))
