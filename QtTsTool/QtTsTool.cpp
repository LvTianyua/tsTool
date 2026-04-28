#include "QtTsTool.h"

#include <QtWidgets/QApplication>
#include <QtWidgets/QVBoxLayout>
#include <QtWidgets/QHBoxLayout>
#include <QtWidgets/QGridLayout>
#include <QtWidgets/QGroupBox>
#include <QtWidgets/QLabel>
#include <QtWidgets/QHeaderView>
#include <QtWidgets/QFileDialog>
#include <QtWidgets/QMessageBox>
#include <QtWidgets/QTextEdit>
#include <QDateTime>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QTextStream>

#include "QtTsTool.h"

static const int COL_CHECK   = 0;
static const int COL_CONTEXT = 1;
static const int COL_SOURCE  = 2;
static const int COL_OLD     = 3;

QtTsTool::QtTsTool(QWidget *parent)
    : QMainWindow(parent)
    , m_oldLoaded(false)
{
    buildUi();
    setWindowTitle(tr("Qt TS Diff Tool"));
    resize(900, 640);
}

QtTsTool::~QtTsTool() {}

void QtTsTool::buildUi()
{
    QWidget *central = new QWidget(this);
    setCentralWidget(central);

    QVBoxLayout *mainLay = new QVBoxLayout(central);
    mainLay->setSpacing(6);
    mainLay->setContentsMargins(8, 8, 8, 8);

    // --- Files group ---
    QGroupBox *grpFiles = new QGroupBox(tr("TS Files"), central);
    QGridLayout *gridFiles = new QGridLayout(grpFiles);

    auto addFileRow = [&](int row, const QString &label,
                          QLineEdit *&edit, QPushButton *&btn,
                          const QString &ph)
    {
        gridFiles->addWidget(new QLabel(label, grpFiles), row, 0);
        edit = new QLineEdit(grpFiles);
        edit->setPlaceholderText(ph);
        gridFiles->addWidget(edit, row, 1);
        btn = new QPushButton(tr("Browse..."), grpFiles);
        btn->setFixedWidth(90);
        gridFiles->addWidget(btn, row, 2);
    };

    addFileRow(0, tr("Old TS (baseline, optional):"),
               m_editOldTs, m_btnBrowseOld,
               tr("Leave empty to treat all entries as new..."));
    addFileRow(1, tr("New TS (with additions):"),
               m_editNewTs, m_btnBrowseNew,
               tr("Select the new .ts file..."));

    m_btnCompare = new QPushButton(tr("Compare"), grpFiles);
    QHBoxLayout *hCmp = new QHBoxLayout;
    hCmp->addWidget(m_btnCompare);
    hCmp->addStretch();
    gridFiles->addLayout(hCmp, 2, 0, 1, 3);
    gridFiles->setColumnStretch(1, 1);
    mainLay->addWidget(grpFiles);

    // --- Diff table ---
    QGroupBox *grpDiff = new QGroupBox(tr("Diff Entries (new / changed sources)"), central);
    QVBoxLayout *vDiff = new QVBoxLayout(grpDiff);

    m_table = new QTableWidget(0, 4, grpDiff);
    m_table->setHorizontalHeaderLabels({
        tr("Sel"), tr("Context"), tr("Source"), tr("Old Translation")
    });
    m_table->horizontalHeader()->setSectionResizeMode(COL_CHECK,   QHeaderView::Fixed);
    m_table->horizontalHeader()->setSectionResizeMode(COL_CONTEXT, QHeaderView::ResizeToContents);
    m_table->horizontalHeader()->setSectionResizeMode(COL_SOURCE,  QHeaderView::Stretch);
    m_table->horizontalHeader()->setSectionResizeMode(COL_OLD,     QHeaderView::Stretch);
    m_table->setColumnWidth(COL_CHECK, 48);
    m_table->setSelectionBehavior(QAbstractItemView::SelectRows);
    m_table->setEditTriggers(QAbstractItemView::NoEditTriggers);
    m_table->setAlternatingRowColors(true);
    m_table->verticalHeader()->setVisible(false);
    vDiff->addWidget(m_table);

    QHBoxLayout *hBtns = new QHBoxLayout;
    m_btnSelectAll  = new QPushButton(tr("Select All"),  grpDiff);
    m_btnSelectNone = new QPushButton(tr("Select None"), grpDiff);
    m_btnSaveIni    = new QPushButton(tr("Save INI"),    grpDiff);
    hBtns->addWidget(m_btnSelectAll);
    hBtns->addWidget(m_btnSelectNone);
    hBtns->addStretch();
    hBtns->addWidget(m_btnSaveIni);
    vDiff->addLayout(hBtns);
    mainLay->addWidget(grpDiff, 1);

    // --- Apply INI to TS group ---
    QGroupBox *grpApply = new QGroupBox(tr("Apply INI to TS"), central);
    QGridLayout *gridApply = new QGridLayout(grpApply);

    gridApply->addWidget(new QLabel(tr("Root Dir (contains .ts files & lang subdirs):"), grpApply), 0, 0);
    m_editIniTsDir = new QLineEdit(grpApply);
    m_editIniTsDir->setPlaceholderText(tr("Directory with .ts files and language subfolders containing *_diff.ini..."));
    gridApply->addWidget(m_editIniTsDir, 0, 1);
    m_btnBrowseIniTsDir = new QPushButton(tr("Browse..."), grpApply);
    m_btnBrowseIniTsDir->setFixedWidth(90);
    gridApply->addWidget(m_btnBrowseIniTsDir, 0, 2);
    gridApply->setColumnStretch(1, 1);

    m_btnApplyIniToTs = new QPushButton(tr("Apply INI translations to TS files"), grpApply);
    gridApply->addWidget(m_btnApplyIniToTs, 1, 0, 1, 3);
    mainLay->addWidget(grpApply);

    // --- Log group ---
    QGroupBox *grpLog = new QGroupBox(tr("Log"), central);
    grpLog->setMaximumHeight(140);
    QVBoxLayout *vLog = new QVBoxLayout(grpLog);
    m_log = new QTextEdit(grpLog);
    m_log->setReadOnly(true);
    m_log->document()->setMaximumBlockCount(500);
    vLog->addWidget(m_log);
    mainLay->addWidget(grpLog);

    // --- Signals ---
    connect(m_btnBrowseOld,  &QPushButton::clicked, this, &QtTsTool::onBrowseOldTs);
    connect(m_btnBrowseNew,  &QPushButton::clicked, this, &QtTsTool::onBrowseNewTs);
    connect(m_btnCompare,    &QPushButton::clicked, this, &QtTsTool::onCompare);
    connect(m_btnSelectAll,  &QPushButton::clicked, this, &QtTsTool::onSelectAll);
    connect(m_btnSelectNone,      &QPushButton::clicked, this, &QtTsTool::onSelectNone);
    connect(m_btnSaveIni,         &QPushButton::clicked, this, &QtTsTool::onSaveIni);
    connect(m_btnBrowseIniTsDir,  &QPushButton::clicked, this, &QtTsTool::onBrowseIniTsDir);
    connect(m_btnApplyIniToTs,    &QPushButton::clicked, this, &QtTsTool::onApplyIniToTs);
}

void QtTsTool::appendLog(const QString &msg)
{
    QString ts  = QDateTime::currentDateTime().toString("hh:mm:ss");
    QString text = QString("[%1] %2").arg(ts, msg);

    // Escape HTML special chars
    QString escaped = text.toHtmlEscaped();

    QString color;
    if (msg.contains("[FAIL]") || msg.contains("FAILED") || msg.contains("error:") || msg.contains("[SKIP]"))
        color = "#e05252";  // red
    else if (msg.contains("WARNING") || msg.contains("Nothing to save"))
        color = "#e0b000";  // yellow
    else
        color = "";         // default

    if (!color.isEmpty())
        m_log->append(QString("<span style='color:%1'>%2</span>").arg(color, escaped));
    else
        m_log->append(escaped);

    // Auto-scroll to bottom
    QTextCursor c = m_log->textCursor();
    c.movePosition(QTextCursor::End);
    m_log->setTextCursor(c);
}



void QtTsTool::onBrowseOldTs()
{
    QString p = QFileDialog::getOpenFileName(
        this, tr("Select Old TS"), QString(), tr("TS Files (*.ts)"));
    if (!p.isEmpty()) m_editOldTs->setText(p);
}

void QtTsTool::onBrowseNewTs()
{
    QString p = QFileDialog::getOpenFileName(
        this, tr("Select New TS"), QString(), tr("TS Files (*.ts)"));
    if (!p.isEmpty()) m_editNewTs->setText(p);
}


void QtTsTool::onCompare()
{
    QString newPath = m_editNewTs->text().trimmed();
    if (newPath.isEmpty())
    {
        QMessageBox::warning(this, tr("Warning"), tr("Please select the new TS file first."));
        return;
    }

    QString err;
    if (!TsParser::load(newPath, m_newTs, err))
    {
        QMessageBox::critical(this, tr("Load Failed"), err);
        return;
    }
    appendLog(tr("Loaded new TS: %1  (%2 contexts)")
              .arg(newPath).arg(m_newTs.contexts.size()));

    QMap<QString, QMap<QString, QString>> oldMap;
    m_oldLoaded = false;
    QString oldPath = m_editOldTs->text().trimmed();
    if (!oldPath.isEmpty())
    {
        if (!TsParser::load(oldPath, m_oldTs, err))
        {
            QMessageBox::critical(this, tr("Load Failed"), err);
            return;
        }
        appendLog(tr("Loaded old TS: %1  (%2 contexts)")
                  .arg(oldPath).arg(m_oldTs.contexts.size()));
        m_oldLoaded = true;
        for (const TsContext &ctx : m_oldTs.contexts)
            for (const TsMessage &msg : ctx.messages)
                oldMap[ctx.name][msg.source] = msg.translation;
    }

    m_table->setRowCount(0);

    int diffCount = 0;
    for (const TsContext &ctx : m_newTs.contexts)
    {
        for (const TsMessage &msg : ctx.messages)
        {
            // 有旧版时：只输出旧版中不存在该 source 的条目（新增 key）
            // 无旧版时：输出全部条目
            if (m_oldLoaded)
            {
                const bool existsInOld = oldMap.contains(ctx.name)
                                         && oldMap[ctx.name].contains(msg.source);
                if (existsInOld)
                    continue;
            }

            int row = m_table->rowCount();
            m_table->insertRow(row);

            QTableWidgetItem *chk = new QTableWidgetItem;
            chk->setCheckState(Qt::Checked);
            chk->setFlags(Qt::ItemIsEnabled | Qt::ItemIsUserCheckable);
            m_table->setItem(row, COL_CHECK, chk);

            auto makeItem = [](const QString &text)
            {
                QTableWidgetItem *it = new QTableWidgetItem(text);
                it->setFlags(Qt::ItemIsEnabled | Qt::ItemIsSelectable);
                return it;
            };

            m_table->setItem(row, COL_CONTEXT, makeItem(ctx.name));
            m_table->setItem(row, COL_SOURCE,  makeItem(msg.source));

            QString oldTrans;
            if (m_oldLoaded && oldMap.contains(ctx.name))
                oldTrans = oldMap[ctx.name].value(msg.source);
            m_table->setItem(row, COL_OLD, makeItem(oldTrans));

            ++diffCount;
        }
    }

    appendLog(tr("Compare done: %1 diff/new entries found.").arg(diffCount));

    if (diffCount > 0)
    {
        // Auto-export INI next to the new TS file
        QString iniPath = QFileInfo(newPath).dir().filePath(
            QFileInfo(newPath).completeBaseName() + "_diff.ini");
        exportIni(iniPath);
    }
}

void QtTsTool::onSelectAll()
{
    for (int i = 0; i < m_table->rowCount(); ++i)
        m_table->item(i, COL_CHECK)->setCheckState(Qt::Checked);
}

void QtTsTool::onSelectNone()
{
    for (int i = 0; i < m_table->rowCount(); ++i)
        m_table->item(i, COL_CHECK)->setCheckState(Qt::Unchecked);
}

void QtTsTool::onSaveIni()
{
    if (m_table->rowCount() == 0)
    {
        QMessageBox::warning(this, tr("Warning"), tr("No diff entries to save. Please compare files first."));
        return;
    }

    QString iniPath = QFileDialog::getSaveFileName(
        this, tr("Save INI"), QString(), tr("INI Files (*.ini)"));
    if (iniPath.isEmpty())
        return;

    exportIni(iniPath);
}

void QtTsTool::exportIni(const QString &iniPath)
{
    QFile file(iniPath);
    if (!file.open(QIODevice::WriteOnly | QIODevice::Text))
    {
        appendLog(tr("[FAIL] Cannot write INI file: %1").arg(iniPath));
        return;
    }

    QTextStream out(&file);
    out.setCodec("UTF-8");

    int saved = 0;
    for (int i = 0; i < m_table->rowCount(); ++i)
    {
        if (m_table->item(i, COL_CHECK)->checkState() != Qt::Checked)
            continue;
        QString source   = m_table->item(i, COL_SOURCE)->text();
        QString oldTrans = m_table->item(i, COL_OLD)->text();
        source.replace('\n', "\\n");
        oldTrans.replace('\n', "\\n");
        out << "source=" << source << "\n";
        ++saved;
    }

    file.close();
    appendLog(tr("INI saved: %1 entries -> %2").arg(saved).arg(iniPath));
    QMessageBox::information(this, tr("Done"),
        tr("Saved %1 diff entries to:\n%2").arg(saved).arg(iniPath));
}

// ---------------------------------------------------------------------------
// Apply INI to TS
// ---------------------------------------------------------------------------

static const QMap<QString, QString> &langStemToDirMap()
{
    static QMap<QString, QString> m;
    if (m.isEmpty())
    {
        m["chinese"]             = QString::fromUtf8("\xe7\xae\x80\xe4\xbd\x93\xe4\xb8\xad\xe6\x96\x87"); // 简体中文
        m["chinesetrad"]         = QString::fromUtf8("\xe7\xb9\x81\xe4\xbd\x93\xe4\xb8\xad\xe6\x96\x87"); // 繁体中文
        m["deutsch"]             = QString::fromUtf8("\xe5\xbe\xb7\xe8\xaf\xad");                         // 德语
        m["french"]              = QString::fromUtf8("\xe6\xb3\x95\xe8\xaf\xad");                         // 法语
        m["italian"]             = QString::fromUtf8("\xe6\x84\x8f\xe5\xa4\xa7\xe5\x88\xa9\xe8\xaf\xad"); // 意大利语
        m["japanese"]            = QString::fromUtf8("\xe6\x97\xa5\xe8\xaf\xad");                         // 日语
        m["korean"]              = QString::fromUtf8("\xe9\x9f\xa9\xe8\xaf\xad");                         // 韩语
        m["portuguesa"]          = QString::fromUtf8("\xe8\x91\xa1\xe8\x90\x84\xe7\x89\x99\xe8\xaf\xad"); // 葡萄牙语
        m["spanish"]             = QString::fromUtf8("\xe8\xa5\xbf\xe7\x8f\xad\xe7\x89\x99\xe8\xaf\xad"); // 西班牙语
        m["arabic"]              = QString::fromUtf8("\xe9\x98\xbf\xe6\x8b\x89\xe4\xbc\xaf\xe8\xaf\xad"); // 阿拉伯语
        m["polish"]              = QString::fromUtf8("\xe6\xb3\xa2\xe5\x85\xb0\xe8\xaf\xad");             // 波兰语
        m["dutch"]               = QString::fromUtf8("\xe8\x8d\xb7\xe5\x85\xb0\xe8\xaf\xad");             // 荷兰语
        m["norwegian"]           = QString::fromUtf8("\xe6\x8c\xaa\xe5\xa8\x81\xe8\xaf\xad");             // 挪威语
        m["swedish"]             = QString::fromUtf8("\xe7\x91\x9e\xe5\x85\xb8\xe8\xaf\xad");             // 瑞典语
        m["thai"]                = QString::fromUtf8("\xe6\xb3\xb0\xe8\xaf\xad");                         // 泰语
        m["turkish"]             = QString::fromUtf8("\xe5\x9c\x9f\xe8\x80\xb3\xe5\x85\xb6\xe8\xaf\xad"); // 土耳其语
        m["hungarian"]           = QString::fromUtf8("\xe5\x8c\x88\xe7\x89\x99\xe5\x88\xa9\xe8\xaf\xad"); // 匈牙利语
        m["indonesian"]          = QString::fromUtf8("\xe5\x8d\xb0\xe5\xb0\xbc\xe8\xaf\xad");             // 印尼语
        m["malay"]               = QString::fromUtf8("\xe9\xa9\xac\xe6\x9d\xa5\xe8\xa5\xbf\xe4\xba\x9a\xe8\xaf\xad"); // 马来西亚语
        m["danish"]              = QString::fromUtf8("\xe4\xb8\xb9\xe9\xba\xa6\xe8\xaf\xad");             // 丹麦语
        m["russian"]             = QString::fromUtf8("\xe4\xbf\x84\xe8\xaf\xad");                         // 俄语
        m["finnish"]             = QString::fromUtf8("\xe8\x8a\xac\xe5\x85\xb0\xe8\xaf\xad");             // 芬兰语
        m["greek"]               = QString::fromUtf8("\xe5\xb8\x8c\xe8\x85\x8a\xe8\xaf\xad");             // 希腊语
        m["vietnamese"]          = QString::fromUtf8("\xe8\xb6\x8a\xe5\x8d\x97\xe8\xaf\xad");             // 越南语
        m["hindi"]               = QString::fromUtf8("\xe5\x8d\xb0\xe5\x9c\xb0\xe8\xaf\xad");             // 印地语
        m["ukrainian"]           = QString::fromUtf8("\xe4\xb9\x8c\xe5\x85\x8b\xe5\x85\xb0\xe8\xaf\xad"); // 乌克兰语
        m["brazilianportuguese"] = QString::fromUtf8("\xe5\xb7\xb4\xe8\xa5\xbf\xe8\x91\xa1\xe8\x90\x84\xe7\x89\x99\xe8\xaf\xad"); // 巴西葡萄牙语
        // Alternate spellings / prefixes found in the wild
        m["svenska"]             = QString::fromUtf8("\xe7\x91\x9e\xe5\x85\xb8\xe8\xaf\xad");             // 瑞典语 (Swedish)
        m["mungarian"]           = QString::fromUtf8("\xe5\x8c\x88\xe7\x89\x99\xe5\x88\xa9\xe8\xaf\xad"); // 匈牙利语 (Hungarian typo)
        m["portuguese"]          = QString::fromUtf8("\xe8\x91\xa1\xe8\x90\x84\xe7\x89\x99\xe8\xaf\xad"); // 葡萄牙语
        m["mainland"]            = QString::fromUtf8("\xe7\xae\x80\xe4\xbd\x93\xe4\xb8\xad\xe6\x96\x87"); // 简体中文
    }
    return m;
}

QString QtTsTool::matchLangDir(const QString &tsStem, const QStringList &langDirs)
{
    const QMap<QString, QString> &table = langStemToDirMap();

    // Try each underscore-separated part from right to left, then the full stem
    QStringList parts = tsStem.toLower().split('_', Qt::SkipEmptyParts);
    // Build candidate tokens: each individual part, plus the full stem
    QStringList candidates;
    for (const QString &p : parts)
        candidates << p;
    candidates << tsStem.toLower();

    for (const QString &token : candidates)
    {
        if (token == "english")
            return QString("__english__");
        if (table.contains(token))
        {
            const QString &dir = table[token];
            if (!dir.isEmpty() && langDirs.contains(dir))
                return dir;
        }
    }
    return QString();
}

QMap<QString, QString> QtTsTool::loadDiffIni(const QString &iniPath)
{
    QMap<QString, QString> result;
    QFile f(iniPath);
    if (!f.open(QIODevice::ReadOnly | QIODevice::Text))
        return result;

    QTextStream in(&f);
    in.setCodec("UTF-8");

    QString lastSource;
    while (!in.atEnd())
    {
        QString line = in.readLine();
        if (line.startsWith("source="))
        {
            lastSource = line.mid(7); // text after "source="
            lastSource.replace("\\n", "\n");
        }
        else if (line.startsWith("translation=") && !lastSource.isEmpty())
        {
            QString trans = line.mid(12);
            trans.replace("\\n", "\n");
            result[lastSource] = trans;
            lastSource.clear();
        }
    }
    return result;
}

void QtTsTool::onBrowseIniTsDir()
{
    QString dir = QFileDialog::getExistingDirectory(
        this, tr("Select Root Directory"), QString());
    if (!dir.isEmpty())
        m_editIniTsDir->setText(dir);
}

void QtTsTool::onApplyIniToTs()
{
    QString rootDir = m_editIniTsDir->text().trimmed();
    if (rootDir.isEmpty() || !QDir(rootDir).exists())
    {
        QMessageBox::warning(this, tr("Warning"), tr("Please select a valid root directory."));
        return;
    }

    QDir root(rootDir);

    // Collect all language subdirectories
    QStringList langDirs = root.entryList(QStringList(), QDir::Dirs | QDir::NoDotAndDotDot);
    appendLog(tr("Root: %1").arg(rootDir));
    appendLog(tr("Lang dirs found: [%1]").arg(langDirs.join(", ")));

    // Collect all .ts files in root
    QStringList tsFiles = root.entryList(QStringList() << "*.ts", QDir::Files);
    appendLog(tr("TS files found: [%1]").arg(tsFiles.join(", ")));

    if (tsFiles.isEmpty())
    {
        QMessageBox::warning(this, tr("Warning"), tr("No .ts files found in the selected directory."));
        return;
    }

    int totalMerged = 0;
    int tsProcessed = 0;

    for (const QString &tsFile : tsFiles)
    {
        QString tsStem = QFileInfo(tsFile).completeBaseName();
        QString tsPath = root.absoluteFilePath(tsFile);

        // Match to a language directory
        QString langDir = matchLangDir(tsStem, langDirs);
        if (langDir.isEmpty())
        {
            appendLog(tr("[SKIP] %1 -> no matching language directory found").arg(tsFile));
            continue;
        }

        QMap<QString, QString> srcTransMap;

        if (langDir == "__english__")
        {
            // For English: pick any lang dir that has an ini to get the source list
            QString anyIniPath;
            for (const QString &ld2 : langDirs)
            {
                QDir d2(root.absoluteFilePath(ld2));
                QStringList ini2 = d2.entryList({"*_diff.ini", "*.ini"}, QDir::Files);
                if (!ini2.isEmpty()) { anyIniPath = d2.absoluteFilePath(ini2.first()); break; }
            }
            if (anyIniPath.isEmpty())
            {
                appendLog(tr("[SKIP] %1 -> no INI found in any language directory").arg(tsFile));
                continue;
            }
            // Read source= lines only; translation = source itself
            QFile f(anyIniPath);
            if (f.open(QIODevice::ReadOnly | QIODevice::Text))
            {
                QTextStream in(&f);
                in.setCodec("UTF-8");
                while (!in.atEnd())
                {
                    QString line = in.readLine();
                    if (line.startsWith("source="))
                    {
                        QString src = line.mid(7);
                        src.replace("\\n", "\n");
                        if (!src.isEmpty())
                            srcTransMap[src] = src;
                    }
                }
            }
            langDir = QFileInfo(anyIniPath).dir().dirName();
        }
        else
        {
            // Find *_diff.ini inside that language directory
            QDir ld(root.absoluteFilePath(langDir));
            QStringList iniFiles = ld.entryList({"*_diff.ini", "*.ini"}, QDir::Files);
            if (iniFiles.isEmpty())
            {
                appendLog(tr("[SKIP] %1 -> no INI file in %2").arg(tsFile, langDir));
                continue;
            }
            QString iniPath = ld.absoluteFilePath(iniFiles.first());
            srcTransMap = loadDiffIni(iniPath);
        }

        if (srcTransMap.isEmpty())
        {
            appendLog(tr("[SKIP] %1 -> INI is empty").arg(tsFile));
            continue;
        }

        // Load the ts to find which context to use
        TsFile tsData;
        QString err;
        if (!TsParser::load(tsPath, tsData, err))
        {
            appendLog(tr("[FAIL] Cannot load %1: %2").arg(tsFile, err));
            continue;
        }

        // Always merge new entries into QObject context.
        QString contextName = QString("QObject");

        // Build the translation map expected by TsParser::merge
        QMap<QString, QMap<QString, QString>> mergeMap;
        for (auto it = srcTransMap.begin(); it != srcTransMap.end(); ++it)
            mergeMap[contextName][it.key()] = it.value();

        if (!TsParser::merge(tsPath, mergeMap, err))
        {
            appendLog(tr("[FAIL] Merge failed for %1: %2").arg(tsFile, err));
            continue;
        }

        appendLog(tr("[OK] %1 <- %2  (%3 entries, context: %4)")
                  .arg(tsFile, langDir).arg(srcTransMap.size()).arg(contextName));
        totalMerged += srcTransMap.size();
        ++tsProcessed;
    }

    appendLog(tr("=== Done: %1 TS files updated, %2 total entries merged ===")
              .arg(tsProcessed).arg(totalMerged));
    QMessageBox::information(this, tr("Done"),
        tr("Updated %1 TS file(s), %2 total entries merged.")
        .arg(tsProcessed).arg(totalMerged));
}
