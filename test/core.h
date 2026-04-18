// ==========================================================
// core.h - pure C++ logic extracted from the firmware
//
// These functions have no Arduino/ESP32 dependencies, so we
// can compile them on a host machine (macOS, Linux) and unit-
// test the math directly. Keeps the Arduino side honest.
//
// If you change the firmware copies of these functions, change
// here too (or -- better -- have the firmware #include this
// header once we're sure it doesn't break the Arduino build).
// ==========================================================
#pragma once

#include <string>
#include <cstdint>

namespace core {

// -- Battery voltage to percent (linear map, clamped 0..100) --
// Must match battery.ino's batteryPercent().
inline int batteryPercent(float volts, float emptyV = 3.0f, float fullV = 4.2f) {
    float denom = fullV - emptyV;
    if (denom <= 0.0f) return 0;
    int pct = (int)((volts - emptyV) / denom * 100.0f);
    if (pct < 0)   pct = 0;
    if (pct > 100) pct = 100;
    return pct;
}

// -- mm:ss formatter (matches display.ino's formatTime) -------
inline std::string formatTime(uint32_t ms) {
    uint32_t secs = ms / 1000;
    int m = secs / 60;
    int s = secs % 60;
    std::string out = std::to_string(m) + ":";
    if (s < 10) out += "0";
    out += std::to_string(s);
    return out;
}

// -- Base64 (matches spotify.ino's base64Encode) --------------
inline std::string base64Encode(const std::string& input) {
    const char* b =
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    std::string out;
    int val = 0, valb = -6;
    for (unsigned char c : input) {
        val = (val << 8) + c;
        valb += 8;
        while (valb >= 0) {
            out += b[(val >> valb) & 0x3F];
            valb -= 6;
        }
    }
    if (valb > -6) out += b[((val << 8) >> (valb + 8)) & 0x3F];
    while (out.size() % 4) out += '=';
    return out;
}

// -- Progress bar fill width ----------------------------------
// Pure pixel math for the track progress bar.
inline int progressFillWidth(uint32_t progressMs, uint32_t durationMs, int barW) {
    if (durationMs == 0) return 0;
    int w = (int)((float)progressMs / durationMs * barW);
    if (w < 0)     w = 0;
    if (w > barW)  w = barW;
    return w;
}

// -- Double-tap classifier ------------------------------------
// Given two release timestamps (ms), returns true if they
// fall within the double-tap window. Matches buttons.ino.
inline bool isDoubleTap(uint32_t firstReleaseMs, uint32_t secondPressMs, uint32_t doubleTapWindowMs) {
    return (secondPressMs - firstReleaseMs) <= doubleTapWindowMs;
}

}  // namespace core
