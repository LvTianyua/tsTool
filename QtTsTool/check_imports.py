# coding: utf-8
import struct, os

def get_pe_imports(path):
    """Return list of DLL names imported by a PE file."""
    with open(path, "rb") as f:
        data = f.read()

    # MZ header
    if data[:2] != b"MZ":
        return []
    pe_offset = struct.unpack_from("<I", data, 0x3C)[0]
    if data[pe_offset:pe_offset+4] != b"PE\0\0":
        return []

    # Optional header
    machine = struct.unpack_from("<H", data, pe_offset+4)[0]
    is64 = (machine == 0x8664)
    opt_offset = pe_offset + 24
    magic = struct.unpack_from("<H", data, opt_offset)[0]
    if magic == 0x20b:  # PE32+
        import_rva = struct.unpack_from("<I", data, opt_offset + 104)[0]
    else:
        import_rva = struct.unpack_from("<I", data, opt_offset + 104)[0]

    # Section headers
    num_sections = struct.unpack_from("<H", data, pe_offset+6)[0]
    opt_size     = struct.unpack_from("<H", data, pe_offset+20)[0]
    sec_offset   = pe_offset + 24 + opt_size
    sections = []
    for i in range(num_sections):
        o = sec_offset + i*40
        vaddr  = struct.unpack_from("<I", data, o+12)[0]
        vsize  = struct.unpack_from("<I", data, o+16)[0]
        rawoff = struct.unpack_from("<I", data, o+20)[0]
        sections.append((vaddr, vsize, rawoff))

    def rva_to_offset(rva):
        for vaddr, vsize, rawoff in sections:
            if vaddr <= rva < vaddr + vsize:
                return rawoff + (rva - vaddr)
        return None

    if import_rva == 0:
        return []
    off = rva_to_offset(import_rva)
    if off is None:
        return []

    dlls = []
    while True:
        name_rva = struct.unpack_from("<I", data, off+12)[0]
        if name_rva == 0:
            break
        name_off = rva_to_offset(name_rva)
        if name_off is None:
            break
        end = data.index(b"\x00", name_off)
        dlls.append(data[name_off:end].decode("ascii", errors="replace"))
        off += 20
    return dlls

EXE_DIR = r"D:/tstool/QtTsTool/QtTsTool/x64/Debug"
qt_net  = os.path.join(EXE_DIR, "Qt5Networkd.dll")

print("Qt5Networkd.dll imports:")
for dll in get_pe_imports(qt_net):
    print(f"  {dll}")
