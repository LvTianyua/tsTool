# coding: utf-8
"""
Fix: Debug|x64 must use msvc2019_64, not msvc2019.
Also update our injected include/lib paths to use msvc2019_64 for x64 config.
"""
import re

PROJ      = r"D:/tstool/QtTsTool/QtTsTool/QtTsTool.vcxproj"
QT64      = r"C:/Qt5.15.2/5.15.2/msvc2019_64"
QT32      = r"C:/Qt5.15.2/5.15.2/msvc2019"

with open(PROJ, encoding="utf-8") as f:
    text = f.read()

# Fix QtInstall for Debug|x64 block
# The PropertyGroup with QtSettings label for Debug|x64 uses msvc2019 -> fix to msvc2019_64
text = re.sub(
    r'(<PropertyGroup[^>]*Debug\|x64[^>]*Label="QtSettings"[^>]*>.*?<QtInstall>)msvc2019(</QtInstall>)',
    r'\g<1>msvc2019_64\g<2>',
    text, flags=re.DOTALL
)

# Update our injected AdditionalIncludeDirectories for Debug|x64
text = re.sub(
    r'(<ItemDefinitionGroup Condition="[^"]*Debug\|x64[^"]*"[^>]*>)(.*?)(</ItemDefinitionGroup>)',
    lambda m: m.group(1)
        + m.group(2).replace(
            f"{QT32}/include/QtNetwork;{QT32}/include/QtXml",
            f"{QT64}/include/QtNetwork;{QT64}/include/QtXml"
        ).replace(
            f"{QT32}/lib",
            f"{QT64}/lib"
        )
        + m.group(3),
    text, flags=re.DOTALL
)

with open(PROJ, "w", encoding="utf-8") as f:
    f.write(text)

print("Fixed QtInstall and paths for Debug|x64 to use msvc2019_64")

# Verify
p2 = open(PROJ, encoding="utf-8").read()
for m in re.finditer(r'<QtInstall>[^<]+</QtInstall>', p2):
    print(" QtInstall:", m.group())
