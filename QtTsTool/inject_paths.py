# coding: utf-8
"""
Inject QtNetwork and QtXml include/lib paths directly into the vcxproj
ClCompile ItemDefinitionGroup so they are found regardless of QtModules.
Run this AFTER closing Visual Studio (or while VS has the project closed).
"""
import re

PROJ = r"D:/tstool/QtTsTool/QtTsTool/QtTsTool.vcxproj"
QT   = r"C:/Qt5.15.2/5.15.2/msvc2019"

EXTRA_INC  = f"{QT}/include/QtNetwork;{QT}/include/QtXml"
EXTRA_LIBd = f"Qt5Networkd.lib;Qt5Xmld.lib"
EXTRA_LIBr = f"Qt5Network.lib;Qt5Xml.lib"

with open(PROJ, encoding="utf-8") as f:
    text = f.read()

# ---- patch AdditionalIncludeDirectories ----
# Find the two ClCompile blocks (Debug|x64 and Release|Win32)
# and append our extra includes.

def patch_includes(block):
    if "<AdditionalIncludeDirectories>" in block:
        return block.replace(
            "<AdditionalIncludeDirectories>",
            f"<AdditionalIncludeDirectories>{EXTRA_INC};"
        )
    else:
        # Insert before </ClCompile>
        return block.replace(
            "</ClCompile>",
            f"  <AdditionalIncludeDirectories>{EXTRA_INC};%(AdditionalIncludeDirectories)</AdditionalIncludeDirectories>\n    </ClCompile>"
        )

def patch_deps(block, libs):
    if "<AdditionalDependencies>" in block:
        return block.replace(
            "<AdditionalDependencies>",
            f"<AdditionalDependencies>{libs};"
        )
    else:
        return block.replace(
            "</Link>",
            f"  <AdditionalDependencies>{libs};%(AdditionalDependencies)</AdditionalDependencies>\n    </Link>"
        )

# Split on the two ItemDefinitionGroup sections
# Debug|x64
text = re.sub(
    r'(<ItemDefinitionGroup Condition="[^"]*Debug\|x64[^"]*"[^>]*>)(.*?)(</ItemDefinitionGroup>)',
    lambda m: m.group(1) + patch_includes(patch_deps(m.group(2), EXTRA_LIBd)) + m.group(3),
    text, flags=re.DOTALL
)
# Release|Win32
text = re.sub(
    r'(<ItemDefinitionGroup Condition="[^"]*Release\|Win32[^"]*"[^>]*>)(.*?)(</ItemDefinitionGroup>)',
    lambda m: m.group(1) + patch_includes(patch_deps(m.group(2), EXTRA_LIBr)) + m.group(3),
    text, flags=re.DOTALL
)

# ---- ensure LlmTranslator.h uses QtMoc not ClInclude ----
text = text.replace(
    '<ClInclude Include="LlmTranslator.h"/>',
    '<QtMoc Include="LlmTranslator.h"/>'
)

# ---- ensure QtModules has network;xml (best effort) ----
text = text.replace(
    "<QtModules>core;gui;widgets</QtModules>",
    "<QtModules>core;gui;widgets;network;xml</QtModules>"
)

with open(PROJ, "w", encoding="utf-8") as f:
    f.write(text)

print("Done. Include/lib paths injected.")
print(f"  Extra includes : {EXTRA_INC}")
print(f"  Extra libs(dbg): {EXTRA_LIBd}")
print(f"  Extra libs(rel): {EXTRA_LIBr}")
