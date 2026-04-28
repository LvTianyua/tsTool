# coding: utf-8
p = open(r"D:/tstool/QtTsTool/QtTsTool/QtTsTool.vcxproj", encoding="utf-8").read()
# Find the ItemGroup that contains the source files
import re
for m in re.finditer(r'<ItemGroup>(.*?)</ItemGroup>', p, re.DOTALL):
    block = m.group(1)
    if 'ClCompile' in block or 'QtMoc' in block or 'QtRcc' in block:
        print("=== Found ItemGroup ===")
        print(block.strip())
        print()
