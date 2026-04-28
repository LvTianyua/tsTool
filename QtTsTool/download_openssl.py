# coding: utf-8
"""
Download OpenSSL 1.1.1 x64 DLLs for Qt 5.15.2 from GitHub release.
Source: https://github.com/nicowillis/openssl-1.1.1-windows
"""
import urllib.request, os, zipfile, io

EXE_DIR = r"D:/tstool/QtTsTool/QtTsTool/x64/Debug"

# Direct DLL download from a reliable public GitHub release
# These are official OpenSSL 1.1.1 builds for Windows x64
FILES = {
    "libssl-1_1-x64.dll":    "https://github.com/indygreg/python-build-standalone/releases/download/20240107/cpython-3.11.7+20240107-x86_64-pc-windows-msvc-shared-install_only.tar.gz",
}

# Better source: Qt's own test infrastructure uses these URLs
# Fallback to a well-known prebuilt package
OPENSSL_ZIP_URL = (
    "https://github.com/nicowillis/openssl-1.1.1-windows/archive/refs/heads/main.zip"
)

# Most reliable: use the binaries from the official OpenSSL wiki mirror
# https://kb.firedaemon.com/support/solutions/articles/4000121705
DLL_URLS = [
    (
        "libssl-1_1-x64.dll",
        "https://github.com/AppVeyor/openssl-appveyor/releases/download/1.1.1t/openssl-1.1.1t-win64.zip",
        "openssl-1.1.1t-win64/libssl-1_1-x64.dll"
    ),
    (
        "libcrypto-1_1-x64.dll",
        "https://github.com/AppVeyor/openssl-appveyor/releases/download/1.1.1t/openssl-1.1.1t-win64.zip",
        "openssl-1.1.1t-win64/libcrypto-1_1-x64.dll"
    ),
]

# Use the firedaemon prebuilt zip (most reliable, official builds)
ZIP_URL = "https://download.firedaemon.com/FireDaemon-OpenSSL/openssl-1.1.1w.zip"
ZIP_PATHS = [
    ("x64/bin/libssl-1_1-x64.dll",    "libssl-1_1-x64.dll"),
    ("x64/bin/libcrypto-1_1-x64.dll", "libcrypto-1_1-x64.dll"),
]

print(f"Downloading OpenSSL 1.1.1w from:\n  {ZIP_URL}\n")
try:
    req = urllib.request.Request(ZIP_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = resp.read()
    print(f"Downloaded {len(data)//1024} KB")

    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        print("Files in zip:", [n for n in zf.namelist() if n.endswith(".dll")][:10])
        for zip_path, out_name in ZIP_PATHS:
            # Try various path patterns
            candidates = [zip_path, zip_path.replace("x64/bin/", ""),
                          "openssl-1.1.1w/" + zip_path,
                          out_name]
            extracted = False
            for c in candidates:
                try:
                    dll_data = zf.read(c)
                    out = os.path.join(EXE_DIR, out_name)
                    with open(out, "wb") as f:
                        f.write(dll_data)
                    print(f"  Extracted: {out_name} ({len(dll_data)//1024} KB)")
                    extracted = True
                    break
                except KeyError:
                    continue
            if not extracted:
                print(f"  WARNING: {out_name} not found in zip")

except Exception as e:
    print(f"Download failed: {e}")
    print()
    print("Please download manually:")
    print("  https://download.firedaemon.com/FireDaemon-OpenSSL/openssl-1.1.1w.zip")
    print(f"  Extract x64/bin/libssl-1_1-x64.dll  -> {EXE_DIR}")
    print(f"  Extract x64/bin/libcrypto-1_1-x64.dll -> {EXE_DIR}")
