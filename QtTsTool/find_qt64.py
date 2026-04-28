# coding: utf-8
import os
qt_base = r"C:/Qt5.15.2/5.15.2"
for d in os.listdir(qt_base):
    libdir = os.path.join(qt_base, d, "lib")
    net = os.path.join(libdir, "Qt5Networkd.lib")
    if os.path.isfile(net):
        print("FOUND x64 candidate:", libdir)
    else:
        print("no Qt5Networkd.lib in:", libdir if os.path.isdir(libdir) else d)
