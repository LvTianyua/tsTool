# coding: utf-8
import os, ctypes

dlls = [
    r"D:/drwbackup/main/Output/Release/libcurl.dll",
    r"D:/drwbackup/main/Output/vsdepend/Win32/libcurl.dll",
    r"D:/drwbackup/ChronoSnap1.0.1/Output/vsdepend/Win32/libcurl.dll",
]

import struct

def get_machine(path):
    with open(path, "rb") as f:
        data = f.read(1024)
    if data[:2] != b"MZ":
        return "not PE"
    pe_off = struct.unpack_from("<I", data, 0x3C)[0]
    if data[pe_off:pe_off+4] != b"PE\0\0":
        return "bad PE"
    machine = struct.unpack_from("<H", data, pe_off+4)[0]
    return {0x14c: "x86", 0x8664: "x64", 0xaa64: "ARM64"}.get(machine, hex(machine))

for dll in dlls:
    if os.path.isfile(dll):
        arch = get_machine(dll)
        size = os.path.getsize(dll) // 1024
        print(f"{arch:6}  {size:6} KB  {dll}")
