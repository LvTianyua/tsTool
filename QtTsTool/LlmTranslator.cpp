#include "LlmTranslator.h"

#include <QJsonDocument>
#include <QJsonObject>
#include <QJsonArray>
#include <QUrl>
#include <QUrlQuery>

#include <windows.h>
#include <winhttp.h>
#pragma comment(lib, "winhttp.lib")

// ============================================================
// Helpers
// ============================================================
static QString winHttpRequest(bool isPost,
                               const QString &urlStr,
                               const QString &extraHeaders,
                               const QByteArray &body,
                               QString &err)
{
    QUrl url(urlStr);
    bool https = (url.scheme().toLower() == "https");
    QString host = url.host();
    QString path = url.path();
    if (url.hasQuery())
        path += "?" + url.query(QUrl::FullyEncoded);
    int port = url.port(https ? 443 : 80);

    HINTERNET hSession = WinHttpOpen(
        L"QtTsTool/1.0",
        WINHTTP_ACCESS_TYPE_DEFAULT_PROXY,
        WINHTTP_NO_PROXY_NAME,
        WINHTTP_NO_PROXY_BYPASS, 0);
    if (!hSession) { err = "WinHttpOpen failed"; return {}; }

    HINTERNET hConnect = WinHttpConnect(
        hSession,
        host.toStdWString().c_str(),
        (INTERNET_PORT)port, 0);
    if (!hConnect) {
        WinHttpCloseHandle(hSession);
        err = "WinHttpConnect failed";
        return {};
    }

    DWORD flags = https ? WINHTTP_FLAG_SECURE : 0;
    LPCWSTR method = isPost ? L"POST" : L"GET";
    HINTERNET hRequest = WinHttpOpenRequest(
        hConnect, method,
        path.toStdWString().c_str(),
        nullptr, WINHTTP_NO_REFERER,
        WINHTTP_DEFAULT_ACCEPT_TYPES, flags);
    if (!hRequest) {
        WinHttpCloseHandle(hConnect);
        WinHttpCloseHandle(hSession);
        err = "WinHttpOpenRequest failed";
        return {};
    }

    // Ignore SSL errors (self-signed / expired certs)
    if (https) {
        DWORD opt = SECURITY_FLAG_IGNORE_UNKNOWN_CA
                  | SECURITY_FLAG_IGNORE_CERT_WRONG_USAGE
                  | SECURITY_FLAG_IGNORE_CERT_CN_INVALID
                  | SECURITY_FLAG_IGNORE_CERT_DATE_INVALID;
        WinHttpSetOption(hRequest, WINHTTP_OPTION_SECURITY_FLAGS,
                         &opt, sizeof(opt));
    }

    // Headers
    QString hdrs = extraHeaders;
    if (!hdrs.isEmpty() && !hdrs.endsWith("\r\n"))
        hdrs += "\r\n";
    std::wstring whdrs = hdrs.toStdWString();

    LPCWSTR pHdr  = whdrs.empty() ? WINHTTP_NO_ADDITIONAL_HEADERS : whdrs.c_str();
    DWORD   hdrLen = whdrs.empty() ? 0 : (DWORD)-1L;

    BOOL ok = WinHttpSendRequest(
        hRequest, pHdr, hdrLen,
        isPost ? (LPVOID)body.constData() : WINHTTP_NO_REQUEST_DATA,
        isPost ? (DWORD)body.size() : 0,
        isPost ? (DWORD)body.size() : 0,
        0);

    if (!ok || !WinHttpReceiveResponse(hRequest, nullptr)) {
        DWORD e = GetLastError();
        WinHttpCloseHandle(hRequest);
        WinHttpCloseHandle(hConnect);
        WinHttpCloseHandle(hSession);
        err = QString("WinHttp send/receive failed, error=%1").arg(e);
        return {};
    }

    // Check HTTP status code
    DWORD statusCode = 0;
    DWORD statusSize = sizeof(statusCode);
    WinHttpQueryHeaders(hRequest,
                        WINHTTP_QUERY_STATUS_CODE | WINHTTP_QUERY_FLAG_NUMBER,
                        WINHTTP_HEADER_NAME_BY_INDEX,
                        &statusCode, &statusSize, WINHTTP_NO_HEADER_INDEX);

    // Read response
    QByteArray resp;
    DWORD avail = 0;
    while (WinHttpQueryDataAvailable(hRequest, &avail) && avail > 0) {
        QByteArray chunk(avail, '\0');
        DWORD read = 0;
        WinHttpReadData(hRequest, chunk.data(), avail, &read);
        resp.append(chunk.constData(), read);
    }

    WinHttpCloseHandle(hRequest);
    WinHttpCloseHandle(hConnect);
    WinHttpCloseHandle(hSession);

    // Treat non-2xx as error, embed status + body in err
    if (statusCode < 200 || statusCode >= 300) {
        err = QString("HTTP %1: %2").arg(statusCode)
              .arg(QString::fromUtf8(resp).left(300));
        return {};
    }

    return QString::fromUtf8(resp);
}

// ============================================================
// TranslateWorker
// ============================================================
void TranslateWorker::setup(Mode mode,
                             const QString &apiUrl, const QString &apiKey,
                             const QString &model,
                             const QString &srcLang, const QString &tgtLang,
                             const QString &email,
                             int sessionId,
                             const QList<QPair<QString,QString>> &items)
{
    m_mode      = mode;
    m_apiUrl    = apiUrl;
    m_apiKey    = apiKey;
    m_model     = model;
    m_srcLang   = srcLang;
    m_tgtLang   = tgtLang;
    m_email     = email;
    m_sessionId = sessionId;
    m_items     = items;
    m_aborted   = false;
}

void TranslateWorker::run()
{
    int total = m_items.size();
    for (int i = 0; i < total; ++i)
    {
        if (m_aborted) break;

        const QString &ctxName = m_items[i].first;
        const QString &source  = m_items[i].second;

        TranslateResult result;
        result.sessionId   = m_sessionId;
        result.contextName = ctxName;
        result.source      = source;

        const int maxRetry = 3;
        for (int attempt = 1; attempt <= maxRetry; ++attempt)
        {
            if (m_aborted) break;

            QString err;
            QString respStr;

            if (m_mode == ModeMyMemory)
            {
                QString langpair = myMemoryLangCode(m_srcLang) + "|"
                                 + myMemoryLangCode(m_tgtLang);
                QUrl url;
                url.setScheme("https");
                url.setHost("api.mymemory.translated.net");
                url.setPath("/get");
                QUrlQuery q;
                q.addQueryItem("q",        source);
                q.addQueryItem("langpair", langpair);
                if (!m_email.isEmpty())
                    q.addQueryItem("de", m_email);
                url.setQuery(q);

                respStr = winHttpRequest(false, url.toString(QUrl::FullyEncoded),
                                         QString(), QByteArray(), err);
                if (!err.isEmpty())
                {
                    result.success  = false;
                    result.errorMsg = QString("[attempt %1/%2] %3")
                                      .arg(attempt).arg(maxRetry).arg(err);
                }
                else
                {
                    QJsonParseError parseErr;
                    QJsonObject obj = QJsonDocument::fromJson(
                        respStr.toUtf8(), &parseErr).object();
                    if (parseErr.error != QJsonParseError::NoError)
                    {
                        result.success  = false;
                        result.errorMsg = QString("[attempt %1/%2] JSON parse error: %3")
                                          .arg(attempt).arg(maxRetry)
                                          .arg(parseErr.errorString());
                    }
                    else
                    {
                        QJsonValue statusVal = obj["responseStatus"];
                        int status = statusVal.isString()
                                     ? statusVal.toString().toInt()
                                     : statusVal.toInt();
                        QString text = obj["responseData"].toObject()
                                          ["translatedText"].toString().trimmed();
                        QString details = obj["responseDetails"].toString();
                        if (status == 200 && !text.isEmpty())
                        {
                            result.translation = text;
                            result.success     = true;
                        }
                        else
                        {
                            result.success  = false;
                            result.errorMsg = QString("[attempt %1/%2] MyMemory status=%3 details='%4'")
                                              .arg(attempt).arg(maxRetry).arg(status).arg(details);
                        }
                    }
                }
            }
            else // ModeLLM
            {
                QString hdrs =
                    QString("Content-Type: application/json\r\n"
                            "Authorization: Bearer %1\r\n").arg(m_apiKey);
                QByteArray body = buildLlmBody(source).toUtf8();

                respStr = winHttpRequest(true, m_apiUrl, hdrs, body, err);
                if (!err.isEmpty())
                {
                    result.success  = false;
                    result.errorMsg = QString("[attempt %1/%2] %3")
                                      .arg(attempt).arg(maxRetry).arg(err);
                }
                else
                {
                    QJsonObject obj = QJsonDocument::fromJson(respStr.toUtf8()).object();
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
                        result.errorMsg = QString("[attempt %1/%2] LLM response error: %3")
                                          .arg(attempt).arg(maxRetry).arg(respStr.left(200));
                    }
                }
            }

            if (result.success)
                break;

            if (attempt < maxRetry)
                Sleep(1000 * attempt); // back-off: 1s then 2s
        }

        emit resultReady(result);
        emit progressChanged(i + 1, total);
    }
    emit finished();
}

QString TranslateWorker::buildLlmBody(const QString &source) const
{
    QJsonObject sys, usr;
    sys["role"]    = "system";
    sys["content"] = QString(
        "You are a professional software localization translator. "
        "Translate the given UI text to %1. "
        "Output ONLY the translated text, no explanation, no quotes."
    ).arg(m_tgtLang);
    usr["role"]    = "user";
    usr["content"] = source;

    QJsonObject body;
    body["model"]       = m_model;
    body["messages"]    = QJsonArray{sys, usr};
    body["temperature"] = 0.2;
    body["max_tokens"]  = 512;
    return QString::fromUtf8(QJsonDocument(body).toJson(QJsonDocument::Compact));
}

// static
QString TranslateWorker::myMemoryLangCode(const QString &name)
{
    static const struct { const char *display; const char *code; } table[] = {
        { "Arabic",                "ar"    },
        { "Brazilian Portuguese",  "pt-BR" },
        { "Polish",                "pl"    },
        { "Simplified Chinese",    "zh"    },
        { "Danish",                "da"    },
        { "German",                "de"    },
        { "Russian",               "ru"    },
        { "French",                "fr"    },
        { "Traditional Chinese",   "zh-TW" },
        { "Korean",                "ko"    },
        { "Dutch",                 "nl"    },
        { "Malay",                 "ms"    },
        { "Norwegian",             "no"    },
        { "Japanese",              "ja"    },
        { "Swedish",               "sv"    },
        { "Thai",                  "th"    },
        { "Turkish",               "tr"    },
        { "Spanish",               "es"    },
        { "Hungarian",             "hu"    },
        { "Italian",               "it"    },
        { "Indonesian",            "id"    },
        { "English",               "en"    },
    };
    for (const auto &e : table)
        if (name.contains(e.display, Qt::CaseInsensitive))
            return e.code;
    return name;
}

// ============================================================
// LlmTranslator
// ============================================================
LlmTranslator::LlmTranslator(QObject *parent)
    : QObject(parent)
    , m_mode(ModeMyMemory)
    , m_srcLang("en")
    , m_sessionId(0)
    , m_thread(nullptr)
    , m_worker(nullptr)
{
    qRegisterMetaType<TranslateResult>("TranslateResult");
}

LlmTranslator::~LlmTranslator()
{
    if (m_thread && m_thread->isRunning()) {
        if (m_worker) m_worker->abort();
        m_thread->quit();
        m_thread->wait(3000);
    }
}

void LlmTranslator::translate(const QList<QPair<QString,QString>> &items)
{
    // Clean up previous run
    if (m_thread) {
        m_thread->quit();
        m_thread->wait();
        m_thread->deleteLater();
        m_thread = nullptr;
        m_worker = nullptr;
    }

    m_thread = new QThread(this);
    m_worker = new TranslateWorker;
    m_worker->moveToThread(m_thread);

    TranslateWorker::Mode wmode =
        (m_mode == ModeLLM) ? TranslateWorker::ModeLLM
                            : TranslateWorker::ModeMyMemory;
    ++m_sessionId;
    m_worker->setup(wmode, m_apiUrl, m_apiKey, m_model,
                    m_srcLang, m_tgtLang, m_email, m_sessionId, items);

    connect(m_thread, &QThread::started,  m_worker, &TranslateWorker::run);
    connect(m_worker, &TranslateWorker::resultReady,
            this,     &LlmTranslator::resultReady);
    connect(m_worker, &TranslateWorker::progressChanged,
            this,     &LlmTranslator::progressChanged);
    connect(m_worker, &TranslateWorker::finished,
            this,     &LlmTranslator::finished);
    connect(m_worker, &TranslateWorker::finished,
            m_thread, &QThread::quit);
    connect(m_thread, &QThread::finished,
            m_worker, &QObject::deleteLater);

    m_thread->start();
}

void LlmTranslator::abort()
{
    if (m_worker) m_worker->abort();
}
