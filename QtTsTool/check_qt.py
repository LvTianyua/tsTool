# coding: utf-8
import os
base = r"C:/Qt5.15.2/5.15.2/msvc2019/include"
for d in ["QtNetwork", "QtXml"]:
    full = os.path.join(base, d)
    print(d, "exists:", os.path.isdir(full))

# Also check lib
lib = r"C:/Qt5.15.2/5.15.2/msvc2019/lib"
for name in ["Qt5Network.lib", "Qt5Xml.lib", "Qt5Networkd.lib", "Qt5Xmld.lib"]:
    print(name, "exists:", os.path.isfile(os.path.join(lib, name)))
