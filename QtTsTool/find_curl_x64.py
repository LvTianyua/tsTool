# coding: utf-8
import os, struct

def get_machine(path):
    try:
        with open(path, "rb") as f:
            data = f.read(1024)
        if data[:2] != b"MZ": return "not_PE"
        pe_off = struct.unpack_from("<I", data, 0x3C)[0]
        if data[pe_off:pe_off+4] != b"PE\0\0": return "bad_PE"
        machine = struct.unpack_from("<H", data, pe_off+4)[0]
        return {0x14c: "x86", 0x8664: "x64"}.get(machine, hex(machine))
    except: return "err"

for root, dirs, files in os.walk(r"D:/drwbackup"):
    for f in files:
        if f.lower() in ("libcurl.dll", "curl.dll"):
            full = os.path.join(root, f)
            arch = get_machine(full)
            print(f"{arch}  {os.path.getsize(full)//1024} KB  {full}")
