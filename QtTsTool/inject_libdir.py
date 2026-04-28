# coding: utf-8
"""Add Qt lib directory to AdditionalLibraryDirectories in both Link sections."""
import re

PROJ    = r"D:/tstool/QtTsTool/QtTsTool/QtTsTool.vcxproj"
QT_LIB  = r"C:/Qt5.15.2/5.15.2/msvc2019/lib"

with open(PROJ, encoding="utf-8") as f:
    text = f.read()

def inject_libdir(block):
    if "<AdditionalLibraryDirectories>" in block:
        return block.replace(
            "<AdditionalLibraryDirectories>",
            f"<AdditionalLibraryDirectories>{QT_LIB};"
        )
    else:
        return block.replace(
            "</Link>",
            f"  <AdditionalLibraryDirectories>{QT_LIB};%(AdditionalLibraryDirectories)</AdditionalLibraryDirectories>\n    </Link>"
        )

# Patch both ItemDefinitionGroup/Link sections
text = re.sub(
    r'(<ItemDefinitionGroup Condition="[^"]*Debug\|x64[^"]*"[^>]*>)(.*?)(</ItemDefinitionGroup>)',
    lambda m: m.group(1) + inject_libdir(m.group(2)) + m.group(3),
    text, flags=re.DOTALL
)
text = re.sub(
    r'(<ItemDefinitionGroup Condition="[^"]*Release\|Win32[^"]*"[^>]*>)(.*?)(</ItemDefinitionGroup>)',
    lambda m: m.group(1) + inject_libdir(m.group(2)) + m.group(3),
    text, flags=re.DOTALL
)

with open(PROJ, "w", encoding="utf-8") as f:
    f.write(text)

print("AdditionalLibraryDirectories injected:", QT_LIB)
