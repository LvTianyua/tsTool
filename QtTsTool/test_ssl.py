# coding: utf-8
import ctypes, os, sys

EXE_DIR = r"D:/tstool/QtTsTool/QtTsTool/x64/Debug"

# Check DLL file integrity (try to load them)
for name in ["libcrypto-1_1-x64.dll", "libssl-1_1-x64.dll"]:
    path = os.path.join(EXE_DIR, name)
    try:
        lib = ctypes.WinDLL(path)
        print(f"Load OK: {name}")
    except OSError as e:
        print(f"Load FAIL: {name}  -> {e}")

# Also check Qt's network DLL to see if it links to the right openssl
qt_net = os.path.join(EXE_DIR, "Qt5Networkd.dll")
if os.path.isfile(qt_net):
    print(f"\nQt5Networkd.dll exists: {os.path.getsize(qt_net)//1024} KB")
    # Check its imports using dumpbin if available
    import subprocess
    r = subprocess.run(
        ["dumpbin", "/IMPORTS", qt_net],
        capture_output=True, text=True
    )
    if r.returncode == 0:
        for line in r.stdout.splitlines():
            if "ssl" in line.lower() or "crypto" in line.lower():
                print(" ", line.strip())
    else:
        print("dumpbin not available, trying another way...")
        # Use python to read PE imports
        try:
            import pefile
            pe = pefile.PE(qt_net)
            for entry in pe.DIRECTORY_ENTRY_IMPORT:
                n = entry.dll.decode()
                if "ssl" in n.lower() or "crypto" in n.lower():
                    print(f"  imports: {n}")
        except ImportError:
            print("  (install pefile to check imports)")
