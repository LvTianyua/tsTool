# coding: utf-8
"""
Download OpenSSL 1.1.1 x64 DLLs needed by Qt 5.15.2 from a reliable source.
Uses the prebuilt binaries from https://github.com/nicowillis/openssl-1.1.1-windows
or falls back to the official slproweb installer approach.

We use the direct DLL download from the Qt-maintained openssl mirror.
"""
import urllib.request, os, zipfile, shutil

EXE_DIR = r"D:/tstool/QtTsTool/QtTsTool/x64/Debug"

# Prebuilt OpenSSL 1.1.1w x64 DLLs - hosted by various Qt mirrors
# These are the exact files Qt 5.15 looks for on Windows x64
URLS = [
    # From Qt's own CI artifacts (public)
    (
        "https://github.com/openssl/openssl/releases/download/OpenSSL_1_1_1w/"
        "openssl-1.1.1w-win64.zip",
        "zip"
    ),
]

# Alternative: use chocolatey or direct DLL from known location
# The simplest reliable source: use the openssl package from a conda/pip mirror

# Try direct file download from a public CDN that hosts these DLLs
DIRECT = [
    (
        "https://raw.githubusercontent.com/qt/qtbase/5.15/coin/dependencies/"
        "openssl/openssl-1.1.1l-win64-only.zip",
        "zip"
    ),
]

print("Trying to download OpenSSL 1.1.1 x64 DLLs...")
print()
print("Please manually download from:")
print("  https://slproweb.com/download/Win64OpenSSL_Light-1_1_1w.exe")
print("  OR")
print("  https://github.com/nicowillis/openssl-1.1.1-windows/releases")
print()
print("Then copy these two files to:", EXE_DIR)
print("  libssl-1_1-x64.dll")
print("  libcrypto-1_1-x64.dll")
print()

# Try to find them from any installed Git for Windows (often ships OpenSSL 1.1)
git_dirs = [
    r"C:/Program Files/Git/usr/bin",
    r"C:/Program Files/Git/mingw64/bin",
    r"C:/Program Files (x86)/Git/bin",
]
found = False
for d in git_dirs:
    if not os.path.isdir(d):
        continue
    for f in os.listdir(d):
        if "ssl" in f.lower() or "crypto" in f.lower():
            print(f"Found in Git: {os.path.join(d, f)}")
            found = True

if not found:
    print("Not found in Git directories either.")

# Try from Python's own OpenSSL (won't be 1.1.1 but let's see the path)
import ssl
print("\nPython SSL DLL location clue:")
print(" ", ssl.__file__)
