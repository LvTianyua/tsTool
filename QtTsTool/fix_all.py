# coding: utf-8
"""
One-shot fix script:
  1. Rewrite LlmTranslator.h / LlmTranslator.cpp with clean ASCII-safe content
  2. Rewrite TsParser.h / TsParser.cpp with clean ASCII-safe content
  3. Patch QtTsTool.vcxproj:
       - add network;xml to QtModules
       - register the new .h/.cpp files if not already present
"""

import os

BASE = r"D:/tstool/QtTsTool/QtTsTool"

# ---------------------------------------------------------------------------
# LlmTranslator.h
# ---------------------------------------------------------------------------
LLM_H = """\
#pragma once

#include <QObject>
#include <QString>
#include <QList>
#include <QPair>
#include <QNetworkAccessManager>
#include <QNetworkReply>

struct TranslateResult
{
    QString contextName;
    QString source;
    QString translation;
    bool    success;
    QString errorMsg;
};

class LlmTranslator : public QObject
{
    Q_OBJECT
public:
    explicit LlmTranslator(QObject *parent = nullptr);

    void setApiUrl(const QString &url)          { m_apiUrl     = url;  }
    void setApiKey(const QString &key)          { m_apiKey     = key;  }
    void setModel(const QString &model)         { m_model      = model;}
    void setTargetLanguage(const QString &lang) { m_targetLang = lang; }

    void translate(const QList<QPair<QString, QString>> &items);
    void abort();

signals:
    void resultReady(const TranslateResult &result);
    void finished();
    void progressChanged(int done, int total);

private slots:
    void onReplyFinished(QNetworkReply *reply);

private:
    void    sendNext();
    QString buildRequestBody(const QString &source) const;

    QNetworkAccessManager *m_nam;
    QString m_apiUrl;
    QString m_apiKey;
    QString m_model;
    QString m_targetLang;

    QList<QPair<QString, QString>> m_pending;
    int  m_total;
    int  m_done;
    bool m_aborted;
    int  m_currentIndex;
};
"""

# ---------------------------------------------------------------------------
# LlmTranslator.cpp
# ---------------------------------------------------------------------------
LLM_CPP = """\
#include "LlmTranslator.h"

#include <QJsonDocument>
#include <QJsonObject>
#include <QJsonArray>
#include <QNetworkRequest>
#include <QUrl>

LlmTranslator::LlmTranslator(QObject *parent)
    : QObject(parent)
    , m_nam(new QNetworkAccessManager(this))
    , m_total(0)
    , m_done(0)
    , m_aborted(false)
    , m_currentIndex(0)
{
    connect(m_nam, &QNetworkAccessManager::finished,
            this,  &LlmTranslator::onReplyFinished);
}

void LlmTranslator::translate(const QList<QPair<QString, QString>> &items)
{
    m_pending      = items;
    m_total        = items.size();
    m_done         = 0;
    m_aborted      = false;
    m_currentIndex = 0;

    if (m_pending.isEmpty())
    {
        emit finished();
        return;
    }
    sendNext();
}

void LlmTranslator::abort()
{
    m_aborted = true;
}

void LlmTranslator::sendNext()
{
    if (m_aborted || m_currentIndex >= m_pending.size())
    {
        emit finished();
        return;
    }

    const QPair<QString, QString> &item = m_pending.at(m_currentIndex);

    QNetworkRequest request(QUrl(m_apiUrl));
    request.setHeader(QNetworkRequest::ContentTypeHeader, "application/json");
    request.setRawHeader("Authorization",
                         QString("Bearer %1").arg(m_apiKey).toUtf8());
    request.setAttribute(QNetworkRequest::User, m_currentIndex);

    QByteArray body = buildRequestBody(item.second).toUtf8();
    m_nam->post(request, body);
}

QString LlmTranslator::buildRequestBody(const QString &source) const
{
    QString systemPrompt =
        QString("You are a professional software localization translator. "
                "Translate the given UI text to %1. "
                "Output ONLY the translated text, no explanation, no quotes.")
        .arg(m_targetLang);

    QJsonObject systemMsg;
    systemMsg["role"]    = "system";
    systemMsg["content"] = systemPrompt;

    QJsonObject userMsg;
    userMsg["role"]    = "user";
    userMsg["content"] = source;

    QJsonArray messages;
    messages.append(systemMsg);
    messages.append(userMsg);

    QJsonObject body;
    body["model"]       = m_model;
    body["messages"]    = messages;
    body["temperature"] = 0.2;
    body["max_tokens"]  = 512;

    return QString::fromUtf8(
        QJsonDocument(body).toJson(QJsonDocument::Compact));
}

void LlmTranslator::onReplyFinished(QNetworkReply *reply)
{
    reply->deleteLater();

    int idx = reply->request().attribute(QNetworkRequest::User).toInt();
    const QPair<QString, QString> &item = m_pending.at(idx);

    TranslateResult result;
    result.contextName = item.first;
    result.source      = item.second;

    if (m_aborted)
    {
        result.success  = false;
        result.errorMsg = "Aborted";
        emit resultReady(result);
        emit finished();
        return;
    }

    if (reply->error() != QNetworkReply::NoError)
    {
        result.success  = false;
        result.errorMsg = reply->errorString();
    }
    else
    {
        QByteArray    data = reply->readAll();
        QJsonDocument doc  = QJsonDocument::fromJson(data);
        QJsonObject   obj  = doc.object();

        QJsonArray choices = obj["choices"].toArray();
        if (!choices.isEmpty())
        {
            result.translation =
                choices[0].toObject()["message"]
                          .toObject()["content"].toString().trimmed();
            result.success = true;
        }
        else
        {
            result.success  = false;
            result.errorMsg =
                QString("Unexpected response: %1")
                .arg(QString::fromUtf8(data));
        }
    }

    emit resultReady(result);

    m_done++;
    emit progressChanged(m_done, m_total);

    m_currentIndex++;
    sendNext();
}
"""

# ---------------------------------------------------------------------------
# TsParser.h
# ---------------------------------------------------------------------------
TSPARSER_H = """\
#pragma once

#include <QString>
#include <QList>
#include <QMap>

struct TsMessage
{
    QString source;
    QString translation;
    QString comment;
    bool    isUnfinished;
};

struct TsContext
{
    QString          name;
    QList<TsMessage> messages;
};

struct TsFile
{
    QString          language;
    QString          sourceLanguage;
    QList<TsContext> contexts;
};

class TsParser
{
public:
    static bool load(const QString &filePath, TsFile &out, QString &errorMsg);

    static bool save(const TsFile &baseFile,
                     const QMap<QString, QMap<QString, QString>> &translated,
                     const QString &outPath,
                     QString &errorMsg);
};
"""

# ---------------------------------------------------------------------------
# TsParser.cpp
# ---------------------------------------------------------------------------
TSPARSER_CPP = """\
#include "TsParser.h"

#include <QFile>
#include <QDomDocument>
#include <QDomElement>
#include <QTextStream>

bool TsParser::load(const QString &filePath, TsFile &out, QString &errorMsg)
{
    QFile file(filePath);
    if (!file.open(QIODevice::ReadOnly | QIODevice::Text))
    {
        errorMsg = QString("Cannot open file: %1").arg(filePath);
        return false;
    }

    QDomDocument doc;
    QString parseError;
    int line = 0, col = 0;
    if (!doc.setContent(&file, &parseError, &line, &col))
    {
        errorMsg = QString("XML parse error [%1:%2]: %3")
                   .arg(line).arg(col).arg(parseError);
        return false;
    }
    file.close();

    QDomElement root   = doc.documentElement();
    out.language       = root.attribute("language");
    out.sourceLanguage = root.attribute("sourcelanguage");
    out.contexts.clear();

    QDomNodeList contextNodes = root.elementsByTagName("context");
    for (int i = 0; i < contextNodes.size(); ++i)
    {
        QDomElement ctxElem = contextNodes.at(i).toElement();
        TsContext ctx;
        ctx.name = ctxElem.firstChildElement("name").text();

        QDomNodeList msgNodes = ctxElem.elementsByTagName("message");
        for (int j = 0; j < msgNodes.size(); ++j)
        {
            QDomElement msgElem   = msgNodes.at(j).toElement();
            QDomElement transElem = msgElem.firstChildElement("translation");

            TsMessage msg;
            msg.source      = msgElem.firstChildElement("source").text();
            msg.translation = transElem.text();
            msg.isUnfinished = (transElem.attribute("type") == "unfinished");
            msg.comment     = msgElem.firstChildElement("comment").text();
            ctx.messages.append(msg);
        }
        out.contexts.append(ctx);
    }
    return true;
}

bool TsParser::save(const TsFile &baseFile,
                    const QMap<QString, QMap<QString, QString>> &translated,
                    const QString &outPath,
                    QString &errorMsg)
{
    QDomDocument doc;
    doc.appendChild(doc.createProcessingInstruction(
        "xml", "version=\\"1.0\\" encoding=\\"utf-8\\""));

    QDomElement root = doc.createElement("TS");
    root.setAttribute("version", "2.1");
    if (!baseFile.language.isEmpty())
        root.setAttribute("language", baseFile.language);
    if (!baseFile.sourceLanguage.isEmpty())
        root.setAttribute("sourcelanguage", baseFile.sourceLanguage);
    doc.appendChild(root);

    for (const TsContext &ctx : baseFile.contexts)
    {
        QDomElement ctxElem = doc.createElement("context");

        QDomElement nameElem = doc.createElement("name");
        nameElem.appendChild(doc.createTextNode(ctx.name));
        ctxElem.appendChild(nameElem);

        const QMap<QString, QString> *transMap = nullptr;
        if (translated.contains(ctx.name))
            transMap = &translated[ctx.name];

        for (const TsMessage &msg : ctx.messages)
        {
            QDomElement msgElem = doc.createElement("message");

            QDomElement srcElem = doc.createElement("source");
            srcElem.appendChild(doc.createTextNode(msg.source));
            msgElem.appendChild(srcElem);

            if (!msg.comment.isEmpty())
            {
                QDomElement cmtElem = doc.createElement("comment");
                cmtElem.appendChild(doc.createTextNode(msg.comment));
                msgElem.appendChild(cmtElem);
            }

            QDomElement transElem = doc.createElement("translation");
            if (transMap && transMap->contains(msg.source))
            {
                transElem.appendChild(
                    doc.createTextNode((*transMap)[msg.source]));
            }
            else if (!msg.translation.isEmpty())
            {
                transElem.appendChild(doc.createTextNode(msg.translation));
                if (msg.isUnfinished)
                    transElem.setAttribute("type", "unfinished");
            }
            else
            {
                transElem.setAttribute("type", "unfinished");
            }
            msgElem.appendChild(transElem);
            ctxElem.appendChild(msgElem);
        }
        root.appendChild(ctxElem);
    }

    QFile outFile(outPath);
    if (!outFile.open(QIODevice::WriteOnly | QIODevice::Text))
    {
        errorMsg = QString("Cannot write file: %1").arg(outPath);
        return false;
    }
    QTextStream stream(&outFile);
    stream.setCodec("UTF-8");
    doc.save(stream, 1);
    outFile.close();
    return true;
}
"""

# ---------------------------------------------------------------------------
# Write source files
# ---------------------------------------------------------------------------
files = {
    "LlmTranslator.h":   LLM_H,
    "LlmTranslator.cpp": LLM_CPP,
    "TsParser.h":        TSPARSER_H,
    "TsParser.cpp":      TSPARSER_CPP,
}

for name, content in files.items():
    path = os.path.join(BASE, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Written:", path)

# ---------------------------------------------------------------------------
# Patch QtTsTool.vcxproj
# ---------------------------------------------------------------------------
proj_path = os.path.join(BASE, "QtTsTool.vcxproj")
with open(proj_path, encoding="utf-8") as f:
    proj = f.read()

# 1. Add network;xml modules (replace both occurrences)
proj = proj.replace(
    "<QtModules>core;gui;widgets</QtModules>",
    "<QtModules>core;gui;widgets;network;xml</QtModules>"
)

# 2. Register new files (only if not already present)
NEW_FILES = (
    '    <QtMoc Include="LlmTranslator.h"/>\n'
    '    <ClCompile Include="LlmTranslator.cpp"/>\n'
    '    <ClCompile Include="TsParser.cpp"/>\n'
    '    <ClInclude Include="TsParser.h"/>'
)
ANCHOR = '    <QtMoc Include="QtTsTool.h"/>'

if "LlmTranslator.h" not in proj:
    if ANCHOR in proj:
        proj = proj.replace(ANCHOR, ANCHOR + "\n" + NEW_FILES, 1)
        print("vcxproj: new files registered")
    else:
        print("WARNING: anchor not found in vcxproj - add files manually")
else:
    print("vcxproj: new files already registered, skipping")

with open(proj_path, "w", encoding="utf-8") as f:
    f.write(proj)

print("vcxproj: QtModules updated")
print("All done.")
