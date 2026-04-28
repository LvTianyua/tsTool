# coding: utf-8
proj_path = r"D:/tstool/QtTsTool/QtTsTool/QtTsTool.vcxproj"

with open(proj_path, encoding="utf-8") as f:
    content = f.read()

# Upgrade QtModules to include network and xml for both configs
content = content.replace(
    "<QtModules>core;gui;widgets</QtModules>",
    "<QtModules>core;gui;widgets;network;xml</QtModules>"
)

with open(proj_path, "w", encoding="utf-8") as f:
    f.write(content)

print("QtModules patched OK")
