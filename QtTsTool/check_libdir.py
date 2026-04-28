# coding: utf-8
import re
p = open(r"D:/tstool/QtTsTool/QtTsTool/QtTsTool.vcxproj", encoding="utf-8").read()
print("=== AdditionalLibraryDirectories ===")
for m in re.finditer(r"<AdditionalLibraryDirectories>[^<]+</AdditionalLibraryDirectories>", p):
    print(" ", m.group())
print("=== AdditionalDependencies ===")
for m in re.finditer(r"<AdditionalDependencies>[^<]+</AdditionalDependencies>", p):
    print(" ", m.group()[:120])
