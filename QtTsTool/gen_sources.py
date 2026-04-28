# coding: utf-8
import os

dst = r"D:/tstool/QtTsTool/QtTsTool"

h = """\
#pragma once

#include <QtWidgets/QMainWindow>
#include <QtWidgets/QLineEdit>
#include <QtWidgets/QPushButton>
#include <QtWidgets/QComboBox>
#include <QtWidgets/QTableWidget>
#include <QtWidgets/QProgressBar>
#include <QtWidgets/QPlainTextEdit>
#include <QMap>

#include "TsParser.h"
#include "LlmTranslator.h"

class QtTsTool : public QMainWindow
{
    Q_OBJECT
public:
    explicit QtTsTool(QWidget *parent = nullptr);
    ~QtTsTool();

private slots:
    void onBrowseOldTs();
    void onBrowseNewTs();
    void onBrowseOutputTs();
    void onCompare();
    void onSelectAll();
    void onSelectNone();
    void onTranslate();
    void onSaveOutput();
    void onTranslateResult(const TranslateResult &result);
    void onTranslateFinished();
    void onProgressChanged(int done, int total);

private:
    void buildUi();
    void appendLog(const QString &msg);
    void setControlsEnabled(bool enabled);

    QLineEdit    *m_editApiUrl;
    QLineEdit    *m_editApiKey;
    QLineEdit    *m_editModel;
    QComboBox    *m_comboLang;

    QLineEdit    *m_editOldTs;
    QLineEdit    *m_editNewTs;
    QLineEdit    *m_editOutputTs;
    QPushButton  *m_btnBrowseOld;
    QPushButton  *m_btnBrowseNew;
    QPushButton  *m_btnBrowseOutput;
    QPushButton  *m_btnCompare;

    QTableWidget *m_table;
    QPushButton  *m_btnSelectAll;
    QPushButton  *m_btnSelectNone;
    QPushButton  *m_btnTranslate;
    QPushButton  *m_btnSave;

    QProgressBar   *m_progress;
    QPlainTextEdit *m_log;

    TsFile       m_oldTs;
    TsFile       m_newTs;
    bool         m_oldLoaded;

    QMap<QString, QMap<QString, QString>> m_translatedMap;
    LlmTranslator *m_translator;
};
"""

cpp = """\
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
#include <QDateTime>

static const int COL_CHECK   = 0;
static const int COL_CONTEXT = 1;
static const int COL_SOURCE  = 2;
static const int COL_OLD     = 3;
static const int COL_NEW     = 4;

QtTsTool::QtTsTool(QWidget *parent)
    : QMainWindow(parent)
    , m_oldLoaded(false)
    , m_translator(new LlmTranslator(this))
{
    buildUi();
    setWindowTitle(tr("Qt TS Translation Tool"));
    resize(1150, 820);

    connect(m_translator, &LlmTranslator::resultReady,
            this, &QtTsTool::onTranslateResult);
    connect(m_translator, &LlmTranslator::finished,
            this, &QtTsTool::onTranslateFinished);
    connect(m_translator, &LlmTranslator::progressChanged,
            this, &QtTsTool::onProgressChanged);
}

QtTsTool::~QtTsTool() {}

void QtTsTool::buildUi()
{
    QWidget *central = new QWidget(this);
    setCentralWidget(central);

    QVBoxLayout *mainLay = new QVBoxLayout(central);
    mainLay->setSpacing(6);
    mainLay->setContentsMargins(8, 8, 8, 8);

    // --- API group ---
    QGroupBox *grpApi = new QGroupBox(tr("LLM API Config"), central);
    QGridLayout *gridApi = new QGridLayout(grpApi);

    gridApi->addWidget(new QLabel(tr("API URL:"), grpApi), 0, 0);
    m_editApiUrl = new QLineEdit(grpApi);
    m_editApiUrl->setPlaceholderText("https://api.openai.com/v1/chat/completions");
    gridApi->addWidget(m_editApiUrl, 0, 1);

    gridApi->addWidget(new QLabel(tr("API Key:"), grpApi), 0, 2);
    m_editApiKey = new QLineEdit(grpApi);
    m_editApiKey->setEchoMode(QLineEdit::Password);
    m_editApiKey->setPlaceholderText("sk-...");
    gridApi->addWidget(m_editApiKey, 0, 3);

    gridApi->addWidget(new QLabel(tr("Model:"), grpApi), 1, 0);
    m_editModel = new QLineEdit("gpt-4o-mini", grpApi);
    gridApi->addWidget(m_editModel, 1, 1);

    gridApi->addWidget(new QLabel(tr("Target Language:"), grpApi), 1, 2);
    m_comboLang = new QComboBox(grpApi);
    m_comboLang->addItems({
        "Simplified Chinese", "Traditional Chinese", "English",
        "Japanese", "Korean", "French", "German", "Spanish", "Russian"
    });
    gridApi->addWidget(m_comboLang, 1, 3);
    gridApi->setColumnStretch(1, 2);
    gridApi->setColumnStretch(3, 2);
    mainLay->addWidget(grpApi);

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
    addFileRow(2, tr("Output TS:"),
               m_editOutputTs, m_btnBrowseOutput,
               tr("Select output .ts path..."));

    m_btnCompare = new QPushButton(tr("Compare"), grpFiles);
    QHBoxLayout *hCmp = new QHBoxLayout;
    hCmp->addWidget(m_btnCompare);
    hCmp->addStretch();
    gridFiles->addLayout(hCmp, 3, 0, 1, 3);
    gridFiles->setColumnStretch(1, 1);
    mainLay->addWidget(grpFiles);

    // --- Diff table ---
    QGroupBox *grpDiff = new QGroupBox(tr("Diff Entries (new / changed sources)"), central);
    QVBoxLayout *vDiff = new QVBoxLayout(grpDiff);

    m_table = new QTableWidget(0, 5, grpDiff);
    m_table->setHorizontalHeaderLabels({
        tr("Sel"), tr("Context"), tr("Source"),
        tr("Old Translation"), tr("New Translation (AI)")
    });
    m_table->horizontalHeader()->setSectionResizeMode(COL_CHECK,   QHeaderView::Fixed);
    m_table->horizontalHeader()->setSectionResizeMode(COL_CONTEXT, QHeaderView::ResizeToContents);
    m_table->horizontalHeader()->setSectionResizeMode(COL_SOURCE,  QHeaderView::Stretch);
    m_table->horizontalHeader()->setSectionResizeMode(COL_OLD,     QHeaderView::Stretch);
    m_table->horizontalHeader()->setSectionResizeMode(COL_NEW,     QHeaderView::Stretch);
    m_table->setColumnWidth(COL_CHECK, 48);
    m_table->setSelectionBehavior(QAbstractItemView::SelectRows);
    m_table->setEditTriggers(QAbstractItemView::DoubleClicked);
    m_table->setAlternatingRowColors(true);
    m_table->verticalHeader()->setVisible(false);
    vDiff->addWidget(m_table);

    QHBoxLayout *hBtns = new QHBoxLayout;
    m_btnSelectAll  = new QPushButton(tr("Select All"),   grpDiff);
    m_btnSelectNone = new QPushButton(tr("Select None"), grpDiff);
    m_btnTranslate  = new QPushButton(tr("Translate Selected"), grpDiff);
    m_btnSave       = new QPushButton(tr("Save Output TS"), grpDiff);
    hBtns->addWidget(m_btnSelectAll);
    hBtns->addWidget(m_btnSelectNone);
    hBtns->addStretch();
    hBtns->addWidget(m_btnTranslate);
    hBtns->addWidget(m_btnSave);
    vDiff->addLayout(hBtns);
    mainLay->addWidget(grpDiff, 1);

    // --- Log group ---
    QGroupBox *grpLog = new QGroupBox(tr("Log"), central);
    grpLog->setMaximumHeight(140);
    QVBoxLayout *vLog = new QVBoxLayout(grpLog);
    m_progress = new QProgressBar(grpLog);
    m_progress->setValue(0);
    vLog->addWidget(m_progress);
    m_log = new QPlainTextEdit(grpLog);
    m_log->setReadOnly(true);
    m_log->setMaximumBlockCount(500);
    vLog->addWidget(m_log);
    mainLay->addWidget(grpLog);

    // --- Signals ---
    connect(m_btnBrowseOld,    &QPushButton::clicked, this, &QtTsTool::onBrowseOldTs);
    connect(m_btnBrowseNew,    &QPushButton::clicked, this, &QtTsTool::onBrowseNewTs);
    connect(m_btnBrowseOutput, &QPushButton::clicked, this, &QtTsTool::onBrowseOutputTs);
    connect(m_btnCompare,      &QPushButton::clicked, this, &QtTsTool::onCompare);
    connect(m_btnSelectAll,    &QPushButton::clicked, this, &QtTsTool::onSelectAll);
    connect(m_btnSelectNone,   &QPushButton::clicked, this, &QtTsTool::onSelectNone);
    connect(m_btnTranslate,    &QPushButton::clicked, this, &QtTsTool::onTranslate);
    connect(m_btnSave,         &QPushButton::clicked, this, &QtTsTool::onSaveOutput);
}

void QtTsTool::appendLog(const QString &msg)
{
    QString ts = QDateTime::currentDateTime().toString("hh:mm:ss");
    m_log->appendPlainText(QString("[%1] %2").arg(ts, msg));
}

void QtTsTool::setControlsEnabled(bool on)
{
    m_btnCompare->setEnabled(on);
    m_btnTranslate->setEnabled(on);
    m_btnSave->setEnabled(on);
    m_btnBrowseOld->setEnabled(on);
    m_btnBrowseNew->setEnabled(on);
    m_btnBrowseOutput->setEnabled(on);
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

void QtTsTool::onBrowseOutputTs()
{
    QString p = QFileDialog::getSaveFileName(
        this, tr("Save Output TS"), QString(), tr("TS Files (*.ts)"));
    if (!p.isEmpty()) m_editOutputTs->setText(p);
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
    m_translatedMap.clear();

    int diffCount = 0;
    for (const TsContext &ctx : m_newTs.contexts)
    {
        for (const TsMessage &msg : ctx.messages)
        {
            bool isNew = !m_oldLoaded
                         || !oldMap.contains(ctx.name)
                         || !oldMap[ctx.name].contains(msg.source);

            bool isUnfinished = false;
            if (!isNew && m_oldLoaded)
                isUnfinished = oldMap[ctx.name][msg.source].isEmpty();

            if (!isNew && !isUnfinished)
                continue;

            int row = m_table->rowCount();
            m_table->insertRow(row);

            QTableWidgetItem *chk = new QTableWidgetItem;
            chk->setCheckState(Qt::Checked);
            chk->setFlags(Qt::ItemIsEnabled | Qt::ItemIsUserCheckable);
            m_table->setItem(row, COL_CHECK, chk);

            auto makeItem = [](const QString &text, bool editable = false)
            {
                QTableWidgetItem *it = new QTableWidgetItem(text);
                if (!editable)
                    it->setFlags(Qt::ItemIsEnabled | Qt::ItemIsSelectable);
                return it;
            };

            m_table->setItem(row, COL_CONTEXT, makeItem(ctx.name));
            m_table->setItem(row, COL_SOURCE,  makeItem(msg.source));

            QString oldTrans;
            if (m_oldLoaded && oldMap.contains(ctx.name))
                oldTrans = oldMap[ctx.name].value(msg.source);
            m_table->setItem(row, COL_OLD, makeItem(oldTrans));
            m_table->setItem(row, COL_NEW, makeItem(QString(), true));

            ++diffCount;
        }
    }

    appendLog(tr("Compare done: %1 diff/new entries found.").arg(diffCount));
    m_progress->setValue(0);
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

void QtTsTool::onTranslate()
{
    if (m_editApiUrl->text().trimmed().isEmpty() ||
        m_editApiKey->text().trimmed().isEmpty() ||
        m_editModel->text().trimmed().isEmpty())
    {
        QMessageBox::warning(this, tr("Warning"),
            tr("Please fill in the API URL, API Key and Model name."));
        return;
    }

    QList<QPair<QString,QString>> items;
    for (int i = 0; i < m_table->rowCount(); ++i)
    {
        if (m_table->item(i, COL_CHECK)->checkState() == Qt::Checked)
        {
            items.append(qMakePair(
                m_table->item(i, COL_CONTEXT)->text(),
                m_table->item(i, COL_SOURCE)->text()
            ));
        }
    }

    if (items.isEmpty())
    {
        QMessageBox::information(this, tr("Info"), tr("No entries selected."));
        return;
    }

    m_translator->setApiUrl(m_editApiUrl->text().trimmed());
    m_translator->setApiKey(m_editApiKey->text().trimmed());
    m_translator->setModel(m_editModel->text().trimmed());
    m_translator->setTargetLanguage(m_comboLang->currentText());

    m_progress->setMaximum(items.size());
    m_progress->setValue(0);
    setControlsEnabled(false);

    appendLog(tr("Start translating %1 entries -> %2")
              .arg(items.size()).arg(m_comboLang->currentText()));

    m_translator->translate(items);
}

void QtTsTool::onTranslateResult(const TranslateResult &result)
{
    if (result.success)
    {
        for (int i = 0; i < m_table->rowCount(); ++i)
        {
            if (m_table->item(i, COL_CONTEXT)->text() == result.contextName &&
                m_table->item(i, COL_SOURCE)->text()  == result.source)
            {
                m_table->item(i, COL_NEW)->setText(result.translation);
                break;
            }
        }
        m_translatedMap[result.contextName][result.source] = result.translation;
        appendLog(tr("[OK] %1 | %2 => %3")
                  .arg(result.contextName, result.source, result.translation));
    }
    else
    {
        appendLog(tr("[FAIL] %1 | %2  error: %3")
                  .arg(result.contextName, result.source, result.errorMsg));
    }
}

void QtTsTool::onTranslateFinished()
{
    setControlsEnabled(true);
    appendLog(tr("All translation tasks finished."));
}

void QtTsTool::onProgressChanged(int done, int total)
{
    m_progress->setMaximum(total);
    m_progress->setValue(done);
}

void QtTsTool::onSaveOutput()
{
    if (m_newTs.contexts.isEmpty())
    {
        QMessageBox::warning(this, tr("Warning"), tr("Please compare files first."));
        return;
    }

    QString outPath = m_editOutputTs->text().trimmed();
    if (outPath.isEmpty())
    {
        outPath = QFileDialog::getSaveFileName(
            this, tr("Save Output TS"), QString(), tr("TS Files (*.ts)"));
        if (outPath.isEmpty()) return;
        m_editOutputTs->setText(outPath);
    }

    // Sync manual edits from table into translatedMap
    for (int i = 0; i < m_table->rowCount(); ++i)
    {
        QString trans = m_table->item(i, COL_NEW)->text();
        if (!trans.isEmpty())
        {
            m_translatedMap[m_table->item(i, COL_CONTEXT)->text()]
                           [m_table->item(i, COL_SOURCE)->text()] = trans;
        }
    }

    QString err;
    if (!TsParser::save(m_newTs, m_translatedMap, outPath, err))
    {
        QMessageBox::critical(this, tr("Save Failed"), err);
        return;
    }
    appendLog(tr("Saved output TS: %1").arg(outPath));
    QMessageBox::information(this, tr("Done"),
        tr("TS file saved to:\\n%1").arg(outPath));
}
"""

with open(os.path.join(dst, "QtTsTool.h"),   "w", encoding="utf-8") as f:
    f.write(h)
with open(os.path.join(dst, "QtTsTool.cpp"), "w", encoding="utf-8") as f:
    f.write(cpp)

print("Done.")
