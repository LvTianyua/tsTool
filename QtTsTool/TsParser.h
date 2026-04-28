#pragma once

#include <QString>
#include <QList>
#include <QMap>

struct TsMessage
{
    QString source;           // decoded text (for matching/comparison)
    QString sourceRaw;        // original XML inner text (for faithful round-trip output)
    QString translation;      // decoded text (for merging logic)
    QString translationRaw;   // original XML inner text (for faithful round-trip output)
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

    // Merge newTranslations into the TS file at filePath:
    // - existing keys not in newTranslations are kept as-is
    // - keys present in newTranslations are overwritten
    // - keys in newTranslations not present in the file are appended
    //   to the matching context (or a new context is created)
    static bool merge(const QString &filePath,
                      const QMap<QString, QMap<QString, QString>> &newTranslations,
                      QString &errorMsg);
};
