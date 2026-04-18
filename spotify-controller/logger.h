// ==========================================================
// logger.h - structured logging with levels + timestamps
//
// Usage:
//   LOGI("WIFI", "Connected in " + String(ms) + " ms");
//   LOGW("BATT", "Low battery");
//   LOGE("AUTH", "Token refresh failed: " + String(err));
//   LOGD("API", "Free heap " + String(ESP.getFreeHeap()));
//
// Output format:  [00:04:23.215][I][WIFI] Connected in 420 ms
//                  ^HH:MM:SS.mmm since boot
//
// Set the runtime level with LOG_LEVEL below, or define LOG_LEVEL_*
// before including this header.
// ==========================================================
#pragma once

#include <Arduino.h>
#include <stdio.h>

// Log level values (lower = more severe, always printed first)
#define LOG_LEVEL_ERROR 0
#define LOG_LEVEL_WARN  1
#define LOG_LEVEL_INFO  2
#define LOG_LEVEL_DEBUG 3

// Compile-time threshold. Override by defining LOG_LEVEL before include.
#ifndef LOG_LEVEL
#define LOG_LEVEL LOG_LEVEL_INFO
#endif

// The output sink (see telnet.ino) - mirrors Serial + telnet.
class TelnetLogger : public Print {
public:
    size_t write(uint8_t c) override;
    size_t write(const uint8_t* buf, size_t size) override;
};
extern TelnetLogger Log;

// HH:MM:SS.mmm wall-clock time in the configured TIMEZONE.
// Falls back to uptime (since boot) until NTP has synced.
inline void _logTimestamp() {
    struct tm ti;
    char buf[20];
    if (getLocalTime(&ti, /*timeoutMs=*/0)) {
        // Real wall-clock time available
        char hms[10];
        strftime(hms, sizeof(hms), "%H:%M:%S", &ti);
        snprintf(buf, sizeof(buf), "%s.%03lu", hms, millis() % 1000);
    } else {
        // NTP not synced yet - show uptime so logs aren't blank
        unsigned long ms   = millis();
        unsigned long secs = ms / 1000;
        unsigned long mins = secs / 60;
        unsigned long hrs  = mins / 60;
        ms %= 1000; secs %= 60; mins %= 60;
        snprintf(buf, sizeof(buf), "^%02lu:%02lu:%02lu.%03lu", hrs, mins, secs, ms);
    }
    Log.print('[');
    Log.print(buf);
    Log.print(']');
}

// Internal one-line formatter.
inline void _logLine(char level, const char* tag, const String& msg) {
    _logTimestamp();
    Log.print('[');
    Log.print(level);
    Log.print("][");
    Log.print(tag);
    Log.print("] ");
    Log.println(msg);
}

#define LOGE(tag, msg) do { if (LOG_LEVEL >= LOG_LEVEL_ERROR) _logLine('E', tag, String(msg)); } while (0)
#define LOGW(tag, msg) do { if (LOG_LEVEL >= LOG_LEVEL_WARN)  _logLine('W', tag, String(msg)); } while (0)
#define LOGI(tag, msg) do { if (LOG_LEVEL >= LOG_LEVEL_INFO)  _logLine('I', tag, String(msg)); } while (0)
#define LOGD(tag, msg) do { if (LOG_LEVEL >= LOG_LEVEL_DEBUG) _logLine('D', tag, String(msg)); } while (0)
