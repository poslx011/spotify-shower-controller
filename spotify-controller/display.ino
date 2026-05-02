// ==========================================================
// display.ino - TFT drawing, unified redraw(), dim/wake, marquee
//
// Design:
//   redraw() is the ONLY place that draws the main UI. It diffs
//   `shown` (what's on screen) against the current track/batt/bar
//   state and repaints just the changed regions. On wake we zero
//   `shown` so the next redraw() is a full repaint - no more
//   "screen blank after wake" bugs caused by stale cached state.
// ==========================================================
#include <TJpg_Decoder.h>
#include "state.h"
#include "logger.h"

// ---- single source of truth for what's on screen ----
struct DisplayShown {
    String track;
    String artist;
    String album;
    bool   isPlaying  = false;
    int    barFill    = -1;
    String curTime;
    String durTime;
    int    battPct    = -1;
    bool   hasArt     = false;    // true once art has been painted
    bool   everDrawn  = false;    // triggers first-time black fill + button bar
};
static DisplayShown shown;

// Call to force a full repaint on next redraw() (used on wake).
static void invalidateShown() {
    shown = DisplayShown();
}

// TJpg decoder callback - pushes decoded blocks to the display.
bool onJpgBlock(int16_t x, int16_t y, uint16_t w, uint16_t h, uint16_t* bitmap) {
    tft.pushImage(x, y, w, h, bitmap);
    return true;
}

// ---- art ------------------------------------------------
static void paintArtFromBuffer() {
    tft.fillRect(ART_X, ART_Y, ART_DISPLAY, ART_DISPLAY, TFT_BLACK);
    if (artBufLen > 100) {
        TJpgDec.setJpgScale(2);
        TJpgDec.drawJpg(ART_X, ART_Y, artBuf, artBufLen);
        shown.hasArt = true;
    } else {
        tft.fillRect(ART_X, ART_Y, ART_DISPLAY, ART_DISPLAY, 0x1082);
        tft.setTextColor(0x4208, 0x1082);
        tft.setTextSize(1);
        tft.drawCentreString("Loading...", 160, ART_Y + 70, 1);
        shown.hasArt = false;
    }
    tft.drawRect(ART_X - 1, ART_Y - 1, ART_DISPLAY + 2, ART_DISPLAY + 2, 0x2104);
}

// Public: called by spotify.ino after a successful art download.
void onArtUpdated() {
    paintArtFromBuffer();
}

// Public: track changed, new art is in flight. Paint placeholder now
// and clear artBufLen so the old art can't linger if the download fails.
void onArtPending() {
    artBufLen = 0;
    shown.hasArt = false;
    tft.fillRect(ART_X, ART_Y, ART_DISPLAY, ART_DISPLAY, 0x1082);
    tft.setTextColor(0x4208, 0x1082);
    tft.setTextSize(1);
    tft.drawCentreString("Loading...", 160, ART_Y + 70, 1);
    tft.drawRect(ART_X - 1, ART_Y - 1, ART_DISPLAY + 2, ART_DISPLAY + 2, 0x2104);
}

// Public: called when the error overlay expires, to repaint over it.
// The error rect (x=10, y=105, w=300, h=30) is wider than the art area
// (x=85-235), so we must clear the full rect before repainting the art,
// otherwise the left/right tails stay visible as ghost strips.
void repaintArtOverOverlay() {
    // 1. Wipe the entire error banner area back to black
    tft.fillRect(10, 104, 300, 32, TFT_BLACK);

    // 2. Repaint whatever is under the art region
    if (artBufLen > 100) {
        TJpgDec.setJpgScale(2);
        TJpgDec.drawJpg(ART_X, ART_Y, artBuf, artBufLen);
    } else {
        tft.fillRect(ART_X, ART_Y, ART_DISPLAY, ART_DISPLAY, 0x1082);
    }
    // Restore art border (JPEG decode doesn't draw it)
    tft.drawRect(ART_X - 1, ART_Y - 1, ART_DISPLAY + 2, ART_DISPLAY + 2, 0x2104);
}

// ---- status bar -----------------------------------------
void drawStatusBar() {
    if (shown.everDrawn && isPlaying == shown.isPlaying) {
        // still redraw battery + wifi, those can change independently
        drawBatteryIcon();
        drawWifiStrength();
        return;
    }

    tft.fillRect(0, 0, SCREEN_W, 20, 0x0841);
    tft.setTextSize(1);
    if (isPlaying) {
        tft.setTextColor(TFT_GREEN, 0x0841);
        tft.drawString(" >> NOW PLAYING", 4, 6);
    } else {
        tft.setTextColor(TFT_RED, 0x0841);
        tft.drawString(" || PAUSED", 4, 6);
    }
    shown.isPlaying = isPlaying;
    drawBatteryIcon();
    drawWifiStrength();
}

// ---- battery icon ---------------------------------------
void drawBatteryIcon() {
    int bx = 248, by = 4, bw = 22, bh = 12;

    tft.fillRect(bx - 1, by - 1, bw + 5, bh + 2, 0x0841);
    tft.drawRect(bx, by, bw, bh, TFT_WHITE);
    tft.fillRect(bx + bw, by + 3, 2, bh - 6, TFT_WHITE);

    int fillW = (int)((bw - 4) * batteryPct / 100.0);
    uint16_t fillColor = TFT_GREEN;
    if (batteryPct <= 10)      fillColor = TFT_RED;
    else if (batteryPct <= 25) fillColor = TFT_YELLOW;

    if (fillW > 0) {
        tft.fillRect(bx + 2, by + 2, fillW, bh - 4, fillColor);
    }
    shown.battPct = batteryPct;
}

// ---- wifi bars ------------------------------------------
void drawWifiStrength() {
    int rssi = WiFi.RSSI();
    int bars = 0;
    if (rssi > -55)      bars = 4;
    else if (rssi > -65) bars = 3;
    else if (rssi > -75) bars = 2;
    else if (rssi > -85) bars = 1;

    int bx = 290, by = 2;
    tft.fillRect(bx - 2, by, 32, 18, 0x0841);
    for (int i = 0; i < 4; i++) {
        int bh = 4 + i * 4;
        uint16_t color = (i < bars) ? TFT_GREEN : 0x2104;
        tft.fillRect(bx + i * 7, by + (16 - bh), 5, bh, color);
    }
}

// ---- progress bar ---------------------------------------
void drawProgressBar(bool force) {
    if (durationMs == 0) return;

    unsigned long curProg = progressMs;
    if (isPlaying && progressUpdatedAt > 0) {
        curProg += (millis() - progressUpdatedAt);
        if (curProg > durationMs) curProg = durationMs;
    }

    String curStr = formatTime(curProg);
    String durStr = formatTime(durationMs);

    int fillW = (int)((float)curProg / durationMs * BAR_W);
    if (fillW > BAR_W) fillW = BAR_W;

    if (!force && fillW == shown.barFill && curStr == shown.curTime && durStr == shown.durTime) {
        return;
    }

    tft.setTextSize(1);
    tft.setTextColor(0x867D, TFT_BLACK);
    if (force || curStr != shown.curTime) {
        tft.fillRect(0, BAR_TIME_Y - 1, BAR_X - 2, BAR_H + 3, TFT_BLACK);
        tft.drawString(curStr, 8, BAR_TIME_Y);
        shown.curTime = curStr;
    }
    if (force || durStr != shown.durTime) {
        tft.fillRect(BAR_X + BAR_W + 2, BAR_TIME_Y - 1, 42, BAR_H + 3, TFT_BLACK);
        tft.drawString(durStr, 286, BAR_TIME_Y);
        shown.durTime = durStr;
    }

    if (force || fillW != shown.barFill) {
        if (shown.barFill >= 0 && shown.barFill != fillW) {
            int oldDotX = BAR_X + shown.barFill;
            tft.fillRect(oldDotX - 5, BAR_TIME_Y - 4, 11, BAR_H + 8, TFT_BLACK);
        }
        tft.fillRect(BAR_X, BAR_TIME_Y, BAR_W, BAR_H, 0x2104);
        if (fillW > 0) {
            tft.fillRect(BAR_X, BAR_TIME_Y, fillW, BAR_H, TFT_GREEN);
        }
        if (fillW > 0 && fillW < BAR_W) {
            tft.fillCircle(BAR_X + fillW, BAR_TIME_Y + BAR_H / 2, 4, TFT_WHITE);
        }
        shown.barFill = fillW;
    }
}

// ---- button bar -----------------------------------------
void drawButtonBar() {
    tft.fillRect(0, BTN_Y - 4, SCREEN_W, 16, TFT_BLACK);
    tft.drawLine(0, BTN_Y - 4, SCREEN_W, BTN_Y - 4, 0x2104);
    tft.setTextSize(1);
    tft.setTextColor(0x6B4D, TFT_BLACK);
    tft.drawString("|<  PREV", 16, BTN_Y);
    tft.drawCentreString("PLAY / PAUSE", 160, BTN_Y, 1);
    tft.drawString("NEXT  >|", 248, BTN_Y);
}

void showButtonFeedback(const String& msg, uint16_t color) {
    tft.fillRect(0, BTN_Y - 2, SCREEN_W, 14, color);
    tft.setTextColor(TFT_BLACK, color);
    tft.setTextSize(1);
    tft.drawCentreString(msg, 160, BTN_Y, 1);
}

// ---- error overlay --------------------------------------
void showErrorOverlay(const String& msg, uint16_t color) {
    errorMsg = msg;
    errorShownAt = millis();

    tft.fillRect(10, 105, 300, 30, 0x0000);
    tft.drawRect(10, 105, 300, 30, color);
    tft.fillRect(11, 106, 298, 28, 0x0841);
    tft.setTextColor(color, 0x0841);
    tft.setTextSize(1);
    tft.drawCentreString(msg, 160, 115, 1);

    LOGW("UI", msg);
}

// ---- marquee --------------------------------------------
void setupMarquee(const String& text) {
    tft.setTextSize(2);
    int textW = tft.textWidth(text);
    if (textW > 310) {
        marqueeText   = text;
        marqueeMaxOff = textW - 310;
        marqueeOffset = 0;
        marqueePauseStart = true;
        marqueePauseEnd   = false;
        marqueePauseAt = millis();
        lastMarquee    = millis();
    } else {
        marqueeText   = "";
        marqueeMaxOff = 0;
        marqueeOffset = 0;
    }
}

void updateMarquee() {
    if (marqueeMaxOff <= 0) return;
    if (millis() - lastMarquee < MARQUEE_SPEED_MS) return;
    lastMarquee = millis();

    if (marqueePauseStart || marqueePauseEnd) {
        if (millis() - marqueePauseAt < MARQUEE_PAUSE_MS) return;
        if (marqueePauseEnd) {
            marqueeOffset = 0;
            marqueePauseEnd = false;
            marqueePauseStart = true;
            marqueePauseAt = millis();
            tft.fillRect(5, TRACK_Y, 310, 18, TFT_BLACK);
            tft.setTextColor(TFT_WHITE, TFT_BLACK);
            tft.setTextSize(2);
            tft.drawString(marqueeText, 5, TRACK_Y, 1);
            return;
        }
        marqueePauseStart = false;
    }

    marqueeOffset += MARQUEE_STEP_PX;
    if (marqueeOffset >= marqueeMaxOff) {
        marqueeOffset = marqueeMaxOff;
        marqueePauseEnd = true;
        marqueePauseAt = millis();
    }

    tft.fillRect(5, TRACK_Y, 310, 18, TFT_BLACK);
    tft.setTextColor(TFT_WHITE, TFT_BLACK);
    tft.setTextSize(2);
    tft.drawString(marqueeText, 5 - marqueeOffset, TRACK_Y, 1);
}

// ---- THE unified redraw --------------------------------
// Called every time something material changed. Diffs against
// `shown` and repaints only what's different. Fire-and-forget
// from anywhere - no need for caller to know what changed.
void redraw() {
    bool firstDraw = !shown.everDrawn;

    if (firstDraw) {
        tft.fillScreen(TFT_BLACK);
    }

    drawStatusBar();

    // Album art: paint on first draw or if the URL changed (caller
    // will have called onArtUpdated() after the download). On a wake
    // without a URL change, `shown.hasArt` is false and the buffer
    // still holds the last art - so paint from it.
    if (firstDraw || !shown.hasArt) {
        paintArtFromBuffer();
    }

    // Track name
    if (firstDraw || currentTrack != shown.track) {
        tft.fillRect(0, TRACK_Y, SCREEN_W, 18, TFT_BLACK);
        tft.setTextColor(TFT_WHITE, TFT_BLACK);
        tft.setTextSize(2);
        int tw = tft.textWidth(currentTrack);
        if (tw > 310) {
            setupMarquee(currentTrack);
            tft.drawString(currentTrack, 5, TRACK_Y, 1);
        } else {
            setupMarquee("");
            tft.drawCentreString(currentTrack, 160, TRACK_Y, 1);
        }
        shown.track = currentTrack;
    }

    // Artist - Album
    if (firstDraw || currentArtist != shown.artist || currentAlbum != shown.album) {
        tft.fillRect(0, ARTIST_Y, SCREEN_W, 12, TFT_BLACK);
        tft.setTextSize(1);
        String sub = currentArtist;
        if (currentAlbum.length() > 0) sub += "  -  " + currentAlbum;
        if (tft.textWidth(sub) > 310) {
            while (tft.textWidth(sub + "..") > 310 && sub.length() > 1) {
                sub = sub.substring(0, sub.length() - 1);
            }
            sub += "..";
        }
        tft.setTextColor(0xB596, TFT_BLACK);
        tft.drawCentreString(sub, 160, ARTIST_Y, 1);
        shown.artist = currentArtist;
        shown.album  = currentAlbum;
    }

    // Progress bar - force on first draw so times always appear
    if (firstDraw) {
        shown.barFill = -1;
        shown.curTime = "";
        shown.durTime = "";
    }
    drawProgressBar(firstDraw);

    if (firstDraw) {
        drawButtonBar();
        shown.everDrawn = true;
    }
}

// ---- dim / wake -----------------------------------------
void dimDisplay() {
    if (displayDimmed) return;
    LOGI("DIM", "Display off");
    tft.writecommand(0x28);     // ILI9341: Display OFF (blanks panel)
    tft.writecommand(0x10);     // ILI9341: Sleep IN (~5uA panel, vs ~30-60mA active)
    digitalWrite(PIN_BL, LOW);  // Backlight off
    displayDimmed = true;
}

void wakeDisplay() {
    if (!displayDimmed) return;
    LOGI("DIM", "Display on");
    digitalWrite(PIN_BL, HIGH);
    tft.init();                 // Full re-init; this module won't recover from 0x28 alone.
    tft.setRotation(1);
    tft.invertDisplay(true);
    displayDimmed = false;
    lastActivity  = millis();
    invalidateShown();          // full repaint on next redraw()
    redraw();
    lastPoll = 0;               // force an immediate Spotify refetch
}

// ---- time formatter (pure, testable) --------------------
String formatTime(unsigned long ms) {
    unsigned long secs = ms / 1000;
    int m = secs / 60;
    int s = secs % 60;
    return String(m) + ":" + (s < 10 ? "0" : "") + String(s);
}
