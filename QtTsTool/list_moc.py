# coding: utf-8
import os
moc_dir = r"D:/tstool/QtTsTool/QtTsTool/x64/Debug/qt/moc"
if os.path.isdir(moc_dir):
    for f in os.listdir(moc_dir):
        print(f)
else:
    print("moc dir not found:", moc_dir)

proj = open(r"D:/tstool/QtTsTool/QtTsTool/QtTsTool.vcxproj", encoding="utf-8").read()
import re
print("\n=== QtMoc entries ===")
for m in re.finditer(r'QtMoc Include="([^"]+)"', proj):
    print(" ", m.group())
