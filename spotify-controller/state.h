// ==========================================================
// state.h - shared runtime state (extern declarations)
// Actual definitions live in the main .ino. This header lets
// the split .ino files see the globals without duplicate defs.
// ==========================================================
#pragma once

#include <Arduino.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <TFT_eSPI.h>
#include "config.h"

// -- Display ------------------------------------------------
extern TFT_eSPI         tft;
extern WiFiClientSecure spotifyClient;

// -- Spotify auth -------------------------------------------
extern String        accessToken;
extern unsigned long tokenRefreshed;
extern unsigned long lastAuthAttempt;

// -- Current track ------------------------------------------
extern String        currentTrack;
extern String        currentArtist;
extern String        currentAlbum;
extern String        currentArtUrl;
extern bool          isPlaying;
extern unsigned long progressMs;
extern unsigned long durationMs;
extern unsigned long progressUpdatedAt;
extern int           currentVolume;

// -- Album art ----------------------------------------------
// Heap-allocated in setup() so the buffer doesn't count against
// the ESP32's static DRAM segment (which fills up fast).
extern uint8_t* artBuf;
extern uint32_t artBufLen;

// -- Battery ------------------------------------------------
extern float         batteryV;
extern int           batteryPct;
extern unsigned long lastBattCheck;
extern bool          battLowWarned;
extern bool          onUSBPower;
extern int           battCritStreak;  // consecutive critical readings

// -- Loop scheduling ----------------------------------------
extern unsigned long lastPoll;
extern unsigned long lastActivity;
extern unsigned long lastBarDraw;
extern bool          displayDimmed;

// -- Marquee ------------------------------------------------
extern String        marqueeText;
extern int           marqueeOffset;
extern int           marqueeMaxOff;
extern unsigned long lastMarquee;
extern bool          marqueePauseEnd;
extern bool          marqueePauseStart;
extern unsigned long marqueePauseAt;

// -- Error overlay ------------------------------------------
extern String        errorMsg;
extern unsigned long errorShownAt;

// -- Telnet -------------------------------------------------
extern WiFiServer    telnetServer;
extern WiFiClient    telnetClient;

// -- Spotify HTTP response ----------------------------------
// Defined here so Arduino's auto-generated prototypes can see
// the type before any function that returns it.
struct SpotifyResp {
    int    status = 0;
    String body;
};

// -- Forward declarations (cross-file callable API) ---------
// display
void redraw();
void drawProgressBar(bool force = false);
void drawStatusBar();
void drawWifiStrength();
void drawButtonBar();
void drawBatteryIcon();
void showErrorOverlay(const String& msg, uint16_t color);
void showButtonFeedback(const String& msg, uint16_t color);
void updateMarquee();
void setupMarquee(const String& text);
void dimDisplay();
void wakeDisplay();
String formatTime(unsigned long ms);
bool onJpgBlock(int16_t x, int16_t y, uint16_t w, uint16_t h, uint16_t* bitmap);

// buttons
void buttonsBegin();
void handleButtons();

// battery
void readBattery();
int  batteryPercent(float volts);  // pure function (testable)

// spotify
void refreshAccessToken();
void fetchCurrentTrack();
void fetchCurrentVolume();
void spotifyCommand(const String& endpoint, const String& method);
void spotifyVolume(int pct);
void ensureSpotifyConnection();
void drainResponse();
void downloadAndDrawArt(const String& url);
String base64Encode(const String& input);

// power/sleep
void enterDeepSleep();

// telnet / logging
void telnetBegin();
void handleTelnet();

// persistent storage
void prefsBegin();
void prefsSaveVolume(int pct);
int  prefsLoadVolume(int fallback);
void prefsSaveBattLow(bool warned);
bool prefsLoadBattLow();

// web config portal
bool maybeLaunchConfigPortal();  // returns true if portal was launched (won't return to normal loop)
