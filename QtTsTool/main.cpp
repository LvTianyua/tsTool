#include "QtTsTool.h"
#include "QtTsTool.h"
#include <QtWidgets/QApplication>

int main(int argc, char *argv[])
{
    QApplication app(argc, argv);
    QtTsTool window;
    window.show();
    return app.exec();
}
