# coding: utf-8
import os, glob

search_roots = [
    r"C:/",
    r"C:/Windows/System32",
    r"C:/Program Files",
    r"C:/Program Files (x86)",
]

patterns = ["*libssl*", "*libcrypto*", "*ssleay*", "*libeay*"]

found = []
for root in search_roots:
    for pat in patterns:
        for f in glob.glob(os.path.join(root, pat)):
            found.append(f)
        # one level deep
        for f in glob.glob(os.path.join(root, "*", pat)):
            found.append(f)

for f in found:
    print(f)

if not found:
    print("No OpenSSL DLLs found on this system.")
