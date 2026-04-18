// ==========================================================
// buttons.ino - non-blocking button state machine
//
// Each button tracks: debounced press edge, press duration,
// and a pending single-tap timer that fires as a skip/volume
// decision after DOUBLE_TAP_MS unless a second tap arrives.
//
// Why: the old handler had three `while (digitalRead()==LOW)
// delay(10);` loops that blocked the entire loop() - no WiFi
// handling, no watchdog kicks, no OTA. That led to watchdog
// resets when a button was held. This state machine runs in
// constant time and returns instantly.
//
// Semantics (unchanged from before):
//   NEXT single  -> skip forward
//   NEXT double  -> volume + 10
//   PREV single  -> skip back
//   PREV double  -> volume - 10
//   PLAY short   -> play/pause toggle
//   PLAY long    -> deep sleep
// ==========================================================
#include "state.h"
#include "logger.h"

// NB: these are ints, not an enum, because the Arduino preprocessor
// generates function prototypes above user-defined types and chokes
// on "static void fn(BtnKind k)" when BtnKind isn't yet declared.
#define BTN_PREV  0
#define BTN_PLAY  1
#define BTN_NEXT  2
#define BTN_COUNT 3

struct BtnState {
    uint8_t        pin;
    // debounce
    bool           lastRaw       = true;   // HIGH = released (INPUT_PULLUP)
    bool           debouncedHigh = true;
    unsigned long  lastEdge      = 0;
    // press tracking
    bool           pressed       = false;
    unsigned long  pressStart    = 0;
    bool           longFired     = false;
    // single/double-tap pending
    bool           tapPending    = false;
    unsigned long  tapDeadline   = 0;
};

static BtnState btns[BTN_COUNT];

// ---- helpers ---------------------------------------------
static void onSkipNext() {
    LOGI("BTN", "NEXT");
    showButtonFeedback(">> NEXT >>", TFT_CYAN);
    spotifyCommand("/v1/me/player/next", "POST");
    lastPoll = millis() - POLL_MS + 600;
    drawButtonBar();
}

static void onSkipPrev() {
    LOGI("BTN", "PREV");
    showButtonFeedback("<< PREV <<", TFT_CYAN);
    spotifyCommand("/v1/me/player/previous", "POST");
    lastPoll = millis() - POLL_MS + 600;
    drawButtonBar();
}

static void onVolumeUp() {
    if (currentVolume < 0) fetchCurrentVolume();
    currentVolume = min(100, currentVolume + 10);
    LOGI("BTN", "VOL+ " + String(currentVolume) + "%");
    showButtonFeedback("VOL + " + String(currentVolume) + "%", TFT_GREEN);
    spotifyVolume(currentVolume);
    prefsSaveVolume(currentVolume);
    drawButtonBar();
}

static void onVolumeDown() {
    if (currentVolume < 0) fetchCurrentVolume();
    currentVolume = max(0, currentVolume - 10);
    LOGI("BTN", "VOL- " + String(currentVolume) + "%");
    showButtonFeedback("VOL - " + String(currentVolume) + "%", TFT_GREEN);
    spotifyVolume(currentVolume);
    prefsSaveVolume(currentVolume);
    drawButtonBar();
}

static void onPlayShort() {
    String ep = isPlaying ? "/v1/me/player/pause" : "/v1/me/player/play";
    LOGI("BTN", "PLAY " + ep);
    showButtonFeedback(isPlaying ? "PAUSED" : "PLAYING", TFT_GREEN);
    spotifyCommand(ep, "PUT");
    drawButtonBar();
    lastPoll     = millis() - POLL_MS + 600;
    lastActivity = millis();
}

// Fires the single-tap action for a button (when double-tap window expires).
static void fireSingleTap(int k) {
    switch (k) {
        case BTN_NEXT: onSkipNext(); break;
        case BTN_PREV: onSkipPrev(); break;
        case BTN_PLAY: onPlayShort();  break;
        default: break;
    }
}

// Fires the double-tap action for NEXT/PREV (PLAY has no double action).
static void fireDoubleTap(int k) {
    switch (k) {
        case BTN_NEXT: onVolumeUp();  break;
        case BTN_PREV: onVolumeDown(); break;
        default: break;
    }
}

// ---- state machine ---------------------------------------
// Called per button every loop. Edge-triggers on debounced high/low
// transitions; runs in O(1) and never blocks.
static void stepButton(int k) {
    BtnState& b = btns[k];
    unsigned long now = millis();

    // Raw read + debounce
    bool raw = (digitalRead(b.pin) == HIGH);
    if (raw != b.lastRaw) {
        b.lastRaw  = raw;
        b.lastEdge = now;
    }
    if (now - b.lastEdge >= BTN_DEBOUNCE_MS && raw != b.debouncedHigh) {
        b.debouncedHigh = raw;

        if (!b.debouncedHigh) {
            // PRESS edge
            b.pressed    = true;
            b.pressStart = now;
            b.longFired  = false;
            wakeDisplay();
            lastActivity = now;
        } else {
            // RELEASE edge
            if (b.pressed && !b.longFired) {
                // short press - did we already have a pending tap?
                if (b.tapPending) {
                    // second tap within window -> double
                    b.tapPending = false;
                    fireDoubleTap(k);
                } else if (k == BTN_PLAY) {
                    // PLAY has no double action - fire immediately
                    fireSingleTap(k);
                } else {
                    // start tap window
                    b.tapPending  = true;
                    b.tapDeadline = now + DOUBLE_TAP_MS;
                }
            }
            b.pressed = false;
        }
    }

    // Long-press check - only PLAY has a long-press action (deep sleep)
    if (b.pressed && !b.longFired && k == BTN_PLAY) {
        if (now - b.pressStart >= LONG_PRESS_MS) {
            b.longFired = true;
            LOGI("BTN", "Long press -> sleep");
            enterDeepSleep();
            return;
        }
    }

    // Tap deadline expired -> fire single tap
    if (b.tapPending && (long)(now - b.tapDeadline) >= 0) {
        b.tapPending = false;
        fireSingleTap(k);
    }
}

// ---- public API ------------------------------------------
void buttonsBegin() {
    btns[BTN_PREV].pin = PIN_PREV;
    btns[BTN_PLAY].pin = PIN_PLAY;
    btns[BTN_NEXT].pin = PIN_NEXT;
    pinMode(PIN_PREV, INPUT_PULLUP);
    pinMode(PIN_PLAY, INPUT_PULLUP);
    pinMode(PIN_NEXT, INPUT_PULLUP);
}

void handleButtons() {
    for (int i = 0; i < BTN_COUNT; i++) {
        stepButton(i);
    }
}
