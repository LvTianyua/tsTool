# coding: utf-8
import os, glob

# Qt 5.15.2 needs OpenSSL 1.1.x DLLs named:
#   libssl-1_1-x64.dll / libssl-1_1.dll
#   libcrypto-1_1-x64.dll / libcrypto-1_1.dll

targets = [
    "libssl-1_1-x64.dll", "libssl-1_1.dll", "libssl.dll",
    "libcrypto-1_1-x64.dll", "libcrypto-1_1.dll", "libcrypto.dll",
    "ssleay32.dll", "libeay32.dll",
]

search_roots = [
    r"C:/Windows/System32",
    r"C:/Windows/SysWOW64",
    r"C:/Program Files/OpenSSL-Win64",
    r"C:/Program Files/OpenSSL-Win32",
    r"C:/Program Files (x86)/OpenSSL-Win64",
    r"C:/OpenSSL-Win64",
    r"C:/OpenSSL",
    r"C:/Qt5.15.2/5.15.2/msvc2019_64/bin",
]

print("Searching for OpenSSL DLLs...")
for root in search_roots:
    if not os.path.isdir(root):
        continue
    for t in targets:
        p = os.path.join(root, t)
        if os.path.isfile(p):
            print(f"  FOUND: {p}  ({os.path.getsize(p)//1024} KB)")
