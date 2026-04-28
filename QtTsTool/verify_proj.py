# coding: utf-8
import re
p = open(r"D:/tstool/QtTsTool/QtTsTool/QtTsTool.vcxproj", encoding="utf-8").read()
print("=== QtModules ===")
for m in re.finditer(r"<QtModules>[^<]+</QtModules>", p):
    print(" ", m.group())
print("=== Files registered ===")
for m in re.finditer(r'(?:ClCompile|ClInclude|QtMoc) Include="([^"]+)"', p):
    print(" ", m.group())
