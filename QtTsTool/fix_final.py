# coding: utf-8
"""Final fix: ensure LlmTranslator.h is QtMoc and verify all file registrations."""
import re

PROJ = r"D:/tstool/QtTsTool/QtTsTool/QtTsTool.vcxproj"

with open(PROJ, encoding="utf-8") as f:
    text = f.read()

# Fix ClInclude -> QtMoc for LlmTranslator.h
text = text.replace(
    '<ClInclude Include="LlmTranslator.h"/>',
    '<QtMoc Include="LlmTranslator.h"/>'
)

# Also ensure it is present at all (add after QtTsTool.h moc entry if missing)
if '<QtMoc Include="LlmTranslator.h"/>' not in text:
    text = text.replace(
        '<QtMoc Include="QtTsTool.h"/>',
        '<QtMoc Include="QtTsTool.h"/>\n    <QtMoc Include="LlmTranslator.h"/>'
    )
    print("Added LlmTranslator.h as QtMoc")
else:
    print("LlmTranslator.h already QtMoc")

with open(PROJ, "w", encoding="utf-8") as f:
    f.write(text)

# Verify
p2 = open(PROJ, encoding="utf-8").read()
print("\n=== QtMoc entries ===")
for m in re.finditer(r'QtMoc Include="([^"]+)"', p2):
    print(" ", m.group())
print("\n=== ClCompile entries ===")
for m in re.finditer(r'ClCompile Include="([^"]+)"', p2):
    print(" ", m.group())
