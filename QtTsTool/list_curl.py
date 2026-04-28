# coding: utf-8
import os

def list_dir(path, indent=0):
    try:
        for item in sorted(os.listdir(path)):
            full = os.path.join(path, item)
            print(" " * indent + item)
            if os.path.isdir(full) and indent < 4:
                list_dir(full, indent + 2)
    except PermissionError:
        pass

list_dir(r"D:/drwbackup/main")
