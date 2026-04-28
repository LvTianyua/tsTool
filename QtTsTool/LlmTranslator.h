#pragma once

#include <QObject>
#include <QString>
#include <QList>
#include <QPair>
#include <QThread>
#include <QMutex>

struct TranslateResult
{
    int     sessionId;
    QString contextName;
    QString source;
    QString translation;
    bool    success;
    QString errorMsg;
};
Q_DECLARE_METATYPE(TranslateResult)

// ---- Worker: runs in a background thread, uses WinHTTP ----
class TranslateWorker : public QObject
{
    Q_OBJECT
public:
    enum Mode { ModeLLM, ModeMyMemory };

    void setup(Mode mode,
               const QString &apiUrl, const QString &apiKey,
               const QString &model,
               const QString &srcLang, const QString &tgtLang,
               const QString &email,
               int sessionId,
               const QList<QPair<QString,QString>> &items);

public slots:
    void run();
    void abort() { m_aborted = true; }

signals:
    void resultReady(const TranslateResult &result);
    void progressChanged(int done, int total);
    void finished();

private:
    QString winHttpGet(const QString &url, QString &err);
    QString winHttpPost(const QString &url, const QString &headers,
                        const QByteArray &body, QString &err);
    QString buildLlmBody(const QString &source) const;

public:
    static QString myMemoryLangCode(const QString &name);

private:

    Mode    m_mode;
    QString m_apiUrl, m_apiKey, m_model;
    QString m_srcLang, m_tgtLang, m_email;
    int     m_sessionId;
    QList<QPair<QString,QString>> m_items;
    volatile bool m_aborted;
};

// ---- Public facade (lives in main thread) ----
class LlmTranslator : public QObject
{
    Q_OBJECT
public:
    enum Mode { ModeLLM, ModeMyMemory };

    explicit LlmTranslator(QObject *parent = nullptr);
    ~LlmTranslator();

    void setMode(Mode mode)                     { m_mode      = mode;  }
    void setApiUrl(const QString &url)          { m_apiUrl    = url;   }
    void setApiKey(const QString &key)          { m_apiKey    = key;   }
    void setModel(const QString &model)         { m_model     = model; }
    void setSourceLanguage(const QString &lang) { m_srcLang   = lang;  }
    void setTargetLanguage(const QString &lang) { m_tgtLang   = lang;  }
    void setEmail(const QString &email)         { m_email     = email; }

    void translate(const QList<QPair<QString,QString>> &items);
    void abort();
    int  currentSessionId() const { return m_sessionId; }

signals:
    void resultReady(const TranslateResult &result);
    void finished();
    void progressChanged(int done, int total);

private:
    Mode    m_mode;
    QString m_apiUrl, m_apiKey, m_model;
    QString m_srcLang, m_tgtLang, m_email;
    int     m_sessionId;

    QThread         *m_thread;
    TranslateWorker *m_worker;
};
