#include "TsParser.h"

#include <QFile>
#include <QDomDocument>
#include <QDomElement>
#include <QTextStream>
#include <QRegExp>

// Extract a map of decoded-source-text -> raw-XML-inner-text from XML bytes.
// This preserves entities like &quot; exactly as written in the file.
static QMap<QString, QString> extractRawSourceMap(const QByteArray &xmlBytes)
{
    QMap<QString, QString> result;
    QString xml = QString::fromUtf8(xmlBytes);
    // Match each <source>...</source> block
    QRegExp rx("<source>([\\s\\S]*?)</source>", Qt::CaseSensitive, QRegExp::RegExp);
    rx.setMinimal(true);
    int pos = 0;
    while ((pos = rx.indexIn(xml, pos)) != -1)
    {
        QString raw = rx.cap(1);
        // Decode the raw to get the same string Qt DOM would produce, for use as map key
        QString decoded = raw;
        decoded.replace("&amp;",  "&");
        decoded.replace("&lt;",   "<");
        decoded.replace("&gt;",   ">");
        decoded.replace("&quot;", "\"");
        decoded.replace("&apos;", "'");
        // Only store first occurrence (source texts should be unique per context)
        if (!result.contains(decoded))
            result[decoded] = raw;
        pos += rx.matchedLength();
    }
    return result;
}

// ---------------------------------------------------------------------------
// XML helpers
// ---------------------------------------------------------------------------
static QString xmlEscape(const QString &s)
{
    QString out;
    out.reserve(s.size());
    for (const QChar &c : s)
    {
        if      (c == QLatin1Char('&'))  out += QLatin1String("&amp;");
        else if (c == QLatin1Char('<'))  out += QLatin1String("&lt;");
        else if (c == QLatin1Char('>'))  out += QLatin1String("&gt;");
        else if (c == QLatin1Char('"'))  out += QLatin1String("&quot;");
        else                             out += c;
    }
    return out;
}

// Fix bare & < > in raw XML content that are not already part of a tag or entity.
static QString fixBareSpecialChars(const QString &s)
{
    QString out;
    out.reserve(s.size() + 16);
    int i = 0;
    while (i < s.size())
    {
        QChar c = s[i];
        if (c == QLatin1Char('&'))
        {
            // Check if already a valid entity: &amp; &lt; &gt; &quot; &apos; &#...;
            int semi = s.indexOf(';', i + 1);
            bool isEntity = false;
            if (semi != -1 && semi - i <= 10)
            {
                QString candidate = s.mid(i + 1, semi - i - 1);
                if (candidate == "amp" || candidate == "lt" || candidate == "gt" ||
                    candidate == "quot" || candidate == "apos" ||
                    candidate.startsWith('#'))
                    isEntity = true;
            }
            out += isEntity ? QString(c) : QLatin1String("&amp;");
        }
        else if (c == QLatin1Char('<'))
        {
            out += QLatin1String("&lt;");
        }
        else if (c == QLatin1Char('>'))
        {
            out += QLatin1String("&gt;");
        }
        else
        {
            out += c;
        }
        ++i;
    }
    return out;
}

// Normalize embedded newlines inside XML text nodes to LF.
// This avoids duplicated CR when writing with platform-dependent EOL handling.
static QString normalizeInlineNewlines(const QString &s)
{
    QString t = s;
    t.replace("\r\n", "\n");
    t.replace('\r', '\n');
    return t;
}

static void writeMessage(QTextStream &out, const QString &sourceRaw,
                         const QString &translation, const QString &translationRaw,
                         const QString &comment, bool isUnfinished)
{
    out << "    <message>\n";
    QString sourceOut = normalizeInlineNewlines(fixBareSpecialChars(sourceRaw));
    out << "        <source>" << sourceOut << "</source>\n";
    if (!comment.isEmpty())
        out << "        <comment>" << xmlEscape(comment) << "</comment>\n";
    // Use raw translation when available (preserves original entities/tags),
    // otherwise escape the decoded text (new translation from INI).
    QString transOut = translationRaw.isNull() ? xmlEscape(translation) : translationRaw;
    transOut = normalizeInlineNewlines(transOut);
    if (translation.isEmpty() || isUnfinished)
        out << "        <translation type=\"unfinished\">" << transOut << "</translation>\n";
    else
        out << "        <translation>" << transOut << "</translation>\n";
    out << "    </message>\n";
}

// Extract map of decoded-source -> raw-translation-XML-inner-text.
// Pairs are matched in document order: Nth <source> goes with Nth <translation>.
static QMap<QString, QString> extractRawTranslationMap(const QByteArray &xmlBytes)
{
    QMap<QString, QString> result;
    QString xml = QString::fromUtf8(xmlBytes);

    // Match full <message>...</message> blocks
    QRegExp msgRx("<message[^>]*>([\\s\\S]*?)</message>", Qt::CaseSensitive, QRegExp::RegExp);
    msgRx.setMinimal(true);
    QRegExp srcRx("<source>([\\s\\S]*?)</source>", Qt::CaseSensitive, QRegExp::RegExp);
    srcRx.setMinimal(true);
    QRegExp transRx("<translation[^>]*>([\\s\\S]*?)</translation>", Qt::CaseSensitive, QRegExp::RegExp);
    transRx.setMinimal(true);

    int pos = 0;
    while ((pos = msgRx.indexIn(xml, pos)) != -1)
    {
        QString block = msgRx.cap(1);

        QString rawSrc, rawTrans;
        if (srcRx.indexIn(block) != -1)
            rawSrc = srcRx.cap(1);
        if (transRx.indexIn(block) != -1)
            rawTrans = transRx.cap(1);

        if (!rawSrc.isEmpty())
        {
            // Decode source to get the matching key (same as DOM .text())
            QString decoded = rawSrc;
            decoded.replace("&amp;",  "&");
            decoded.replace("&lt;",   "<");
            decoded.replace("&gt;",   ">");
            decoded.replace("&quot;", "\"");
            decoded.replace("&apos;", "'");
            decoded = normalizeInlineNewlines(decoded);
            if (!result.contains(decoded))
                result[decoded] = rawTrans;
        }
        pos += msgRx.matchedLength();
    }
    return result;
}

bool TsParser::load(const QString &filePath, TsFile &out, QString &errorMsg)
{
    QFile file(filePath);
    if (!file.open(QIODevice::ReadOnly))
    {
        errorMsg = QString("Cannot open file: %1").arg(filePath);
        return false;
    }
    QByteArray xmlBytes = file.readAll();
    file.close();

    // Extract raw source and translation texts before DOM touches them
    QMap<QString, QString> rawSourceMap      = extractRawSourceMap(xmlBytes);
    QMap<QString, QString> rawTranslationMap = extractRawTranslationMap(xmlBytes);

    QDomDocument doc;
    QString parseError;
    int line = 0, col = 0;
    if (!doc.setContent(xmlBytes, &parseError, &line, &col))
    {
        errorMsg = QString("XML parse error [%1:%2]: %3")
                   .arg(line).arg(col).arg(parseError);
        return false;
    }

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
            msg.source          = normalizeInlineNewlines(msgElem.firstChildElement("source").text()); // decoded, for matching
            msg.sourceRaw       = rawSourceMap.value(msg.source, xmlEscape(msg.source));
            msg.translation     = transElem.text();
            msg.translationRaw  = rawTranslationMap.value(msg.source, QString());
            msg.isUnfinished    = (transElem.attribute("type") == "unfinished");
            msg.comment         = msgElem.firstChildElement("comment").text();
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
    QFile outFile(outPath);
    if (!outFile.open(QIODevice::WriteOnly))
    {
        errorMsg = QString("Cannot write file: %1").arg(outPath);
        return false;
    }
    QTextStream stream(&outFile);
    stream.setCodec("UTF-8");

    stream << "<?xml version=\"1.0\" encoding=\"utf-8\"?>\n";
    stream << "<!DOCTYPE TS>\n";
    stream << "<TS version=\"2.1\"";
    if (!baseFile.language.isEmpty())
        stream << " language=\"" << baseFile.language << "\"";
    if (!baseFile.sourceLanguage.isEmpty())
        stream << " sourcelanguage=\"" << baseFile.sourceLanguage << "\"";
    stream << ">\n";

    for (const TsContext &ctx : baseFile.contexts)
    {
        stream << "<context>\n";
        stream << "    <name>" << xmlEscape(ctx.name) << "</name>\n";

        const QMap<QString, QString> *transMap = nullptr;
        auto it = translated.find(ctx.name);
        if (it != translated.end())
            transMap = &it.value();

        for (const TsMessage &msg : ctx.messages)
        {
            QString trans;
            QString transRaw;
            bool unfinished = msg.isUnfinished;
            if (transMap && transMap->contains(msg.source))
            {
                // New translation from merge ¡ª plain text, use xmlEscape (transRaw stays null)
                trans = (*transMap)[msg.source];
                unfinished = false;
            }
            else
            {
                // Existing translation ¡ª use original raw to preserve entities/HTML
                trans    = msg.translation;
                transRaw = msg.translationRaw;
            }
            writeMessage(stream, msg.sourceRaw, trans, transRaw, msg.comment, unfinished);
        }
        stream << "</context>\n";
    }

    stream << "</TS>\n";
    outFile.close();
    return true;
}

bool TsParser::merge(const QString &filePath,
                     const QMap<QString, QMap<QString, QString>> &newTranslations,
                     QString &errorMsg)
{
    // 1. Load the existing file (if it exists)
    TsFile existing;
    if (QFile::exists(filePath))
    {
        if (!load(filePath, existing, errorMsg))
            return false;
    }

    // 2. Merge newTranslations into existing
    for (auto ctxIt = newTranslations.begin();
         ctxIt != newTranslations.end(); ++ctxIt)
    {
        const QString &ctxName = ctxIt.key();
        const QMap<QString, QString> &srcMap = ctxIt.value();

        // Find or create the context
        int ctxIdx = -1;
        for (int ci = 0; ci < existing.contexts.size(); ++ci)
        {
            if (existing.contexts[ci].name == ctxName)
            { ctxIdx = ci; break; }
        }
        if (ctxIdx == -1)
        {
            TsContext newCtx;
            newCtx.name = ctxName;
            existing.contexts.append(newCtx);
            ctxIdx = existing.contexts.size() - 1;
        }

        TsContext &ctx = existing.contexts[ctxIdx];

        for (auto srcIt = srcMap.begin(); srcIt != srcMap.end(); ++srcIt)
        {
            const QString &source      = srcIt.key();
            const QString &translation = srcIt.value();

            int msgIdx = -1;
            for (int mi = 0; mi < ctx.messages.size(); ++mi)
            {
                if (ctx.messages[mi].source == source)
                { msgIdx = mi; break; }
            }

            if (msgIdx != -1)
            {
                ctx.messages[msgIdx].translation  = translation;
                ctx.messages[msgIdx].isUnfinished = false;
            }
            else
            {
                TsMessage msg;
                msg.source          = source;
                msg.sourceRaw       = xmlEscape(source);
                msg.translation     = translation;
                msg.translationRaw  = QString(); // plain text from INI, xmlEscape on write
                msg.isUnfinished    = false;
                ctx.messages.append(msg);
            }
        }
    }

    // 3. Build full translatedMap from merged result and save
    QMap<QString, QMap<QString, QString>> allTranslated;
    for (const TsContext &ctx : existing.contexts)
        for (const TsMessage &msg : ctx.messages)
            if (!msg.translation.isEmpty())
                allTranslated[ctx.name][msg.source] = msg.translation;

    return save(existing, allTranslated, filePath, errorMsg);
}
