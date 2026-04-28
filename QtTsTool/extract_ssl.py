# coding: utf-8
import urllib.request, os, zipfile, io

EXE_DIR  = r"D:/tstool/QtTsTool/QtTsTool/x64/Debug"
ZIP_URL  = "https://download.firedaemon.com/FireDaemon-OpenSSL/openssl-1.1.1w.zip"
ZIP_DLLS = [
    ("openssl-1.1/x64/bin/libssl-1_1-x64.dll",    "libssl-1_1-x64.dll"),
    ("openssl-1.1/x64/bin/libcrypto-1_1-x64.dll", "libcrypto-1_1-x64.dll"),
]

print("Downloading OpenSSL 1.1.1w zip...")
req = urllib.request.Request(ZIP_URL, headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req, timeout=60) as resp:
    data = resp.read()
print(f"Downloaded {len(data)//1024} KB")

with zipfile.ZipFile(io.BytesIO(data)) as zf:
    for zip_path, out_name in ZIP_DLLS:
        dll_data = zf.read(zip_path)
        out = os.path.join(EXE_DIR, out_name)
        with open(out, "wb") as f:
            f.write(dll_data)
        print(f"Extracted: {out}  ({len(dll_data)//1024} KB)")

print("Done.")
