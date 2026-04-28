# coding: utf-8
p = open(r"D:/tstool/QtTsTool/QtTsTool/QtTsTool.vcxproj", encoding="utf-8").read()

# LlmTranslator.h has Q_OBJECT -> must be QtMoc, not ClInclude
p = p.replace(
    '    <ClInclude Include="LlmTranslator.h"/>',
    '    <QtMoc Include="LlmTranslator.h"/>'
)

open(r"D:/tstool/QtTsTool/QtTsTool/QtTsTool.vcxproj", "w", encoding="utf-8").write(p)
print("Fixed LlmTranslator.h -> QtMoc")
