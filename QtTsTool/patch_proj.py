# coding: utf-8
proj_path = r"D:/tstool/QtTsTool/QtTsTool/QtTsTool.vcxproj"

with open(proj_path, encoding="utf-8") as f:
    content = f.read()

old = '    <QtMoc Include="QtTsTool.h"/>'
new = (
    '    <QtMoc Include="QtTsTool.h"/>\n'
    '    <QtMoc Include="LlmTranslator.h"/>\n'
    '    <ClCompile Include="LlmTranslator.cpp"/>\n'
    '    <ClCompile Include="TsParser.cpp"/>\n'
    '    <ClInclude Include="TsParser.h"/>'
)

if old in content:
    content = content.replace(old, new, 1)
    with open(proj_path, "w", encoding="utf-8") as f:
        f.write(content)
    print("vcxproj patched OK")
else:
    print("ERROR: anchor not found")
