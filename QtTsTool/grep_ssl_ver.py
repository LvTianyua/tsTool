# coding: utf-8
# Search Qt5Networkd.dll binary for OpenSSL version string
import os, re

path = r"D:/tstool/QtTsTool/QtTsTool/x64/Debug/Qt5Networkd.dll"
data = open(path, "rb").read()

# Look for strings like "OpenSSL 1.1" or "libssl" or "libcrypto"
for pat in [rb"OpenSSL[\x20-\x7e]+", rb"libssl[\x20-\x7e]*", rb"libcrypto[\x20-\x7e]*"]:
    for m in re.finditer(pat, data):
        s = m.group().decode("ascii", errors="replace").strip()
        if len(s) > 4:
            print(s)
