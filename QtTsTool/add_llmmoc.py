# coding: utf-8
p = open(r"D:/tstool/QtTsTool/QtTsTool/QtTsTool.vcxproj", encoding="utf-8").read()

if 'LlmTranslator.h' not in p:
    p = p.replace(
        '<QtMoc Include="QtTsTool.h" />',
        '<QtMoc Include="QtTsTool.h" />\n    <QtMoc Include="LlmTranslator.h" />'
    )
    print("Added LlmTranslator.h")
else:
    # Make sure it's QtMoc not ClInclude
    p = p.replace(
        '<ClInclude Include="LlmTranslator.h" />',
        '<QtMoc Include="LlmTranslator.h" />'
    )
    print("LlmTranslator.h already present - ensured QtMoc")

open(r"D:/tstool/QtTsTool/QtTsTool/QtTsTool.vcxproj", "w", encoding="utf-8").write(p)

# verify
import re
for m in re.finditer(r'QtMoc Include="([^"]+)"', p):
    print("QtMoc:", m.group(1))
