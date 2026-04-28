#pragma once

#include <QtWidgets/QMainWindow>
#include <QtWidgets/QGroupBox>
#include <QtWidgets/QLineEdit>
#include <QtWidgets/QPushButton>
#include <QtWidgets/QTableWidget>
#include <QtWidgets/QTextEdit>
#include <QMap>
#include <QStringList>

#include "TsParser.h"

class QtTsTool : public QMainWindow
{
    Q_OBJECT
public:
    explicit QtTsTool(QWidget *parent = nullptr);
    ~QtTsTool();

private slots:
    void onBrowseOldTs();
    void onBrowseNewTs();
    void onCompare();
    void onSelectAll();
    void onSelectNone();
    void onSaveIni();
    void onBrowseIniTsDir();
    void onApplyIniToTs();

private:
    void buildUi();
    void appendLog(const QString &msg);
    void exportIni(const QString &iniPath);
    // Read a diff ini file into a source->translation map
    static QMap<QString, QString> loadDiffIni(const QString &iniPath);
    // Match a ts filename stem to a language subdirectory name
    static QString matchLangDir(const QString &tsStem, const QStringList &langDirs);

    QLineEdit    *m_editOldTs;
    QLineEdit    *m_editNewTs;
    QPushButton  *m_btnBrowseOld;
    QPushButton  *m_btnBrowseNew;
    QPushButton  *m_btnCompare;

    QTableWidget *m_table;
    QPushButton  *m_btnSelectAll;
    QPushButton  *m_btnSelectNone;
    QPushButton  *m_btnSaveIni;

    // --- Apply INI to TS group ---
    QLineEdit    *m_editIniTsDir;
    QPushButton  *m_btnBrowseIniTsDir;
    QPushButton  *m_btnApplyIniToTs;

    QTextEdit    *m_log;

    TsFile       m_oldTs;
    TsFile       m_newTs;
    bool         m_oldLoaded;
};
