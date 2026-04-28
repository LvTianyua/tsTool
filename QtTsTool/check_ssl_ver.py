# coding: utf-8
import os, ctypes

dll = r"C:/Windows/System32/libcrypto.dll"
print("exists:", os.path.isfile(dll))
print("size:  ", os.path.getsize(dll), "bytes")

# also check for libssl
ssl = r"C:/Windows/System32/libssl.dll"
print("libssl exists:", os.path.isfile(ssl))

# Check Qt's network backend to understand required openssl version
qt_bin = r"C:/Qt5.15.2/5.15.2/msvc2019_64/bin"
for f in os.listdir(qt_bin):
    if "ssl" in f.lower() or "tls" in f.lower() or "bearer" in f.lower():
        print("Qt bin:", f)
