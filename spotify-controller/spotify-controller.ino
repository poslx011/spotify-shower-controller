// ==========================================================
// Shower Music Controller
// ESP32 + ILI9341 TFT + Spotify API
//
// This file is the entry point. It defines all shared globals
// (declared extern in state.h) and wires setup() + loop().
// All feature logic lives in sibling .ino files:
//
//   battery.ino   - ADC + percentage math
//   buttons.ino   - non-blocking state machine
//   display.ino   - unified redraw() + dim/wake + marquee
//   persist.ino   - Preferences wrapper
//   power.ino     - deep sleep + OTA
//   spotify.ino   - Spotify API client (auth, track, art)
//   telnet.ino    - WiFi log sink
//   web_config.ino- boot-time SoftAP config portal
//
// Secrets live in secrets.h (gitignored). Tunables in config.h.
// Logging via LOGI/LOGW/LOGE/LOGD (see logger.h).
// ==========================================================

#include <Arduino.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <Preferences.h>
#include <TFT_eSPI.h>
#include <TJpg_Decoder.h>
#include <ArduinoOTA.h>
#include <esp_task_wdt.h>
#include "driver/rtc_io.h"

#include "config.h"
#include "secrets.h"
#include "state.h"
#include "logger.h"

// ==========================================================
// Global state definitions (declared extern in state.h)
// ==========================================================
TFT_eSPI         tft = TFT_eSPI();
WiFiClientSecure spotifyClient;

String        accessToken      = "";
unsigned long tokenRefreshed   = 0;
unsigned long lastAuthAttempt  = 0;

String        currentTrack     = "";
String        currentArtist    = "";
String        currentAlbum     = "";
String        currentArtUrl    = "";
bool          isPlaying        = false;
unsigned long progressMs       = 0;
unsigned long durationMs       = 0;
unsigned long progressUpdatedAt = 0;
int           currentVolume    = -1;

uint8_t*      artBuf           = nullptr;   // allocated in setup()
uint32_t      artBufLen        = 0;

// IMPORTANT: batteryV starts at 0.0f (not 4.2f) so battery.ino's
// "if (batteryV > 0.5f)" smoothing check fails on first read and we use
// the raw ADC value instead of smoothing against a fake full-battery seed.
// If we initialize to 4.2f, every cold boot anchors the displayed % near
// 100 and takes ~15 minutes of awake-time to converge to truth. Bug
// previously caused the icon to show 70-80% while the cell was actually
// at BMS-trip level.
float         batteryV         = 0.0f;
int           batteryPct       = -1;     // -1 = unknown until first read
unsigned long lastBattCheck    = 0;
bool          battLowWarned    = false;
bool          onUSBPower       = false;
int           battCritStreak   = 0;

// RTC slow memory: preserved across deep-sleep wakes, lost on power cut.
// Saved in enterDeepSleep(), restored in setup() before the first read.
RTC_DATA_ATTR float rtcBatteryV   = 0.0f;
RTC_DATA_ATTR int   rtcBatteryPct = -1;

unsigned long lastPoll         = 0;
unsigned long lastActivity     = 0;
unsigned long lastBarDraw      = 0;
bool          displayDimmed    = false;

String        marqueeText      = "";
int           marqueeOffset    = 0;
int           marqueeMaxOff    = 0;
unsigned long lastMarquee      = 0;
bool          marqueePauseEnd  = false;
bool          marqueePauseStart = true;
unsigned long marqueePauseAt   = 0;

String        errorMsg         = "";
unsigned long errorShownAt     = 0;

WiFiServer    telnetServer(TELNET_PORT);
WiFiClient    telnetClient;

// Forward declaration from power.ino
void otaBegin();

// Forward declaration from display.ino
extern void repaintArtOverOverlay();

// ==========================================================
// WiFi bring-up (reads overrides from Preferences if present)
// ==========================================================
static void wifiBegin() {
    // Read any portal-saved overrides
    Preferences p;
    p.begin("shower", true);
    String ssid = p.getString("wifi_ssid", SECRET_WIFI_SSID);
    String pass = p.getString("wifi_pass", SECRET_WIFI_PASSWORD);
    p.end();

#if USE_STATIC_IP
    IPAddress ip(STATIC_IP_OCTETS);
    IPAddress gw(STATIC_GATEWAY);
    IPAddress nm(STATIC_SUBNET);
    IPAddress dn(STATIC_DNS);
    WiFi.config(ip, gw, nm, dn);
#endif
    WiFi.setAutoReconnect(true);
    WiFi.begin(ssid.c_str(), pass.c_str());
    LOGI("WIFI", "Connecting to " + ssid);
}

// ==========================================================
// SETUP
// ==========================================================
void setup() {
    Serial.begin(115200);
    delay(100);
    Serial.println();
    Serial.println("=============================");
    Serial.println("Shower Music Controller");
    Serial.println("=============================");

    // Allocate art buffer on the heap BEFORE WiFi/TLS grabs chunks of heap
    // and fragments it. 90 KB in BSS overflows ESP32 DRAM static segment;
    // from the heap, plenty of room (~200 KB free at this point).
    artBuf = (uint8_t*)malloc(ART_BUF_SIZE);
    if (!artBuf) {
        Serial.println("FATAL: art buffer malloc failed - art disabled");
    } else {
        Serial.print("Art buffer: ");
        Serial.print(ART_BUF_SIZE);
        Serial.println(" bytes allocated");
    }

    // Boot-time config portal (long-hold PLAY). Returns only if portal
    // wasn't triggered - otherwise loops there until user saves+reboots.
    maybeLaunchConfigPortal();

    // Kick off WiFi first - radio calibrates while we init the rest
    wifiBegin();

    // Buttons + ADC
    buttonsBegin();
    pinMode(PIN_BATT, INPUT);
    analogReadResolution(12);

    // Wake source
    esp_sleep_enable_ext0_wakeup((gpio_num_t)PIN_PLAY, 0);
    rtc_gpio_pullup_en((gpio_num_t)PIN_PLAY);
    rtc_gpio_pulldown_dis((gpio_num_t)PIN_PLAY);

    // Backlight (release deep-sleep hold first)
    gpio_hold_dis((gpio_num_t)PIN_BL);
    pinMode(PIN_BL, OUTPUT);
    digitalWrite(PIN_BL, HIGH);

    // Display
    tft.init();
    tft.setRotation(1);
    tft.invertDisplay(true);
    tft.fillScreen(TFT_BLACK);

    // JPEG decoder (album art): swap bytes for ILI9341, scale 2 = 300->150px,
    // callback pushes decoded blocks to the TFT. Without these calls the
    // art area would stay black because the decoder has no output sink.
    TJpgDec.setJpgScale(2);
    TJpgDec.setSwapBytes(true);
    TJpgDec.setCallback(onJpgBlock);

    tft.setTextColor(TFT_CYAN, TFT_BLACK);
    tft.setTextSize(2);
    tft.drawCentreString("Shower Music", 160, 80, 1);
    tft.setTextSize(1);
    tft.setTextColor(0x867D, TFT_BLACK);
    tft.drawCentreString("Connecting to WiFi...", 160, 120, 1);

    // Persistent state
    prefsBegin();
    currentVolume = prefsLoadVolume(-1);
    battLowWarned = prefsLoadBattLow();
    if (currentVolume >= 0) LOGI("PREFS", "Loaded volume " + String(currentVolume) + "%");

    // Wait for WiFi
    unsigned long wifiStart = millis();
    while (WiFi.status() != WL_CONNECTED) {
        delay(100);
        if (millis() - wifiStart > WIFI_CONNECT_TIMEOUT_MS) {
            LOGE("WIFI", "Timeout - restarting");
            ESP.restart();
        }
    }
    LOGI("WIFI", "Connected in " + String(millis() - wifiStart) + " ms");
    LOGI("WIFI", "IP: " + WiFi.localIP().toString());

    // Enable WiFi modem sleep: radio drops to a lower-power state between
    // beacon intervals. Saves ~30-50 mA average without affecting our 8s
    // poll cadence -- the radio wakes for outgoing packets transparently.
    WiFi.setSleep(true);

    // NTP time sync - fires in the background; logger falls back to uptime
    // until the first sync completes (usually < 1 s on a good connection).
    configTime(0, 0, NTP_SERVER1, NTP_SERVER2);
    setenv("TZ", TIMEZONE, 1);
    tzset();

    // Services that need WiFi
    telnetBegin();
    otaBegin();

    tft.fillScreen(TFT_BLACK);
    tft.setTextColor(TFT_GREEN, TFT_BLACK);
    tft.setTextSize(2);
    tft.drawCentreString("Connected!", 160, 100, 1);
    delay(400);

    // Watchdog: reboot if loop() hangs for WATCHDOG_TIMEOUT_S seconds.
    // Protects against TLS stalls, WiFi driver hangs, etc.
    //
    // IMPORTANT: Arduino-ESP32 3.x already initializes the WDT at boot with
    // a ~5s timeout. We must use reconfigure() (not init()) to raise it,
    // otherwise an HTTP round-trip that exceeds 5s panics us into a boot loop.
#if ESP_IDF_VERSION_MAJOR >= 5
    esp_task_wdt_config_t wdt_cfg = {
        .timeout_ms     = WATCHDOG_TIMEOUT_S * 1000U,
        .idle_core_mask = (1U << configNUM_CORES) - 1U,
        .trigger_panic  = true,
    };
    esp_task_wdt_reconfigure(&wdt_cfg);
#else
    esp_task_wdt_init(WATCHDOG_TIMEOUT_S, /*panic=*/true);
#endif
    esp_task_wdt_add(xTaskGetCurrentTaskHandle());  // register loop task
    LOGI("WDT", "Watchdog armed (" + String(WATCHDOG_TIMEOUT_S) + "s)");

    // Restore battery state from before deep sleep so the icon doesn't
    // briefly flash "??" or jump after the first reading. Only valid after
    // a wake-from-sleep (RTC memory is wiped on power cycle / brownout).
    if (rtcBatteryV > 0.5f) {
        batteryV   = rtcBatteryV;
        batteryPct = rtcBatteryPct;
        LOGI("BATT", "Restored from RTC: " + String(batteryV, 2) +
                     "V (" + String(batteryPct) + "%)");
    }

    // Initial snapshot
    readBattery();
    LOGI("SPOTIFY", "Refreshing token...");
    refreshAccessToken();
    LOGI("SPOTIFY", "Fetching track...");
    fetchCurrentTrack();

    // Guarantee a full UI paint even if the initial fetch hit an error path
    // (auth fail, odd status code, no active device). Without this, after a
    // deep-sleep wake the screen sits on the "Connected!" splash until the
    // next state change - no battery icon, no status bar, no track info.
    redraw();

    lastActivity = millis();
    LOGI("BOOT", "Ready!");
}

// ==========================================================
// LOOP
// ==========================================================
void loop() {
    esp_task_wdt_reset();

    ArduinoOTA.handle();
    handleTelnet();
    handleButtons();

    // Clear error overlay after timeout (repaint the art it sat on top of)
    if (errorMsg.length() > 0 && millis() - errorShownAt > ERROR_DISPLAY_MS) {
        errorMsg = "";
        repaintArtOverOverlay();
    }

    // WiFi drop recovery
    if (WiFi.status() != WL_CONNECTED) {
        showErrorOverlay("WiFi Lost - Reconnecting...", TFT_ORANGE);
        LOGW("WIFI", "Disconnected - reconnecting");
        WiFi.reconnect();
        unsigned long t = millis();
        while (WiFi.status() != WL_CONNECTED && millis() - t < 10000) {
            esp_task_wdt_reset();
            delay(100);
        }
        if (WiFi.status() == WL_CONNECTED) {
            LOGI("WIFI", "Reconnected");
            showErrorOverlay("WiFi Reconnected!", TFT_GREEN);
        } else {
            LOGW("WIFI", "Still disconnected, will retry next loop");
            return;
        }
    }

    // Proactive token refresh (every 50 min, tokens last 60)
    if (tokenRefreshed > 0 && millis() - tokenRefreshed > TOKEN_LIFE_MS) {
        LOGI("AUTH", "Proactive token refresh");
        refreshAccessToken();
    }

    if (millis() - lastPoll > POLL_MS) {
        fetchCurrentTrack();
        lastPoll = millis();
    }

    // Smooth progress bar update
    if (isPlaying && durationMs > 0 && millis() - lastBarDraw > 500) {
        drawProgressBar();
        lastBarDraw = millis();
    }

    updateMarquee();

    // Battery check every 30s
    if (millis() - lastBattCheck > BATT_CHECK_MS) {
        readBattery();
        drawBatteryIcon();

        if (!onUSBPower) {
            if (batteryV <= BATT_LOW_V && batteryV > BATT_CRIT_V && !battLowWarned) {
                showErrorOverlay("Low Battery!", TFT_YELLOW);
                battLowWarned = true;
                prefsSaveBattLow(true);
            }
            // Only force sleep after SUSTAINED low voltage - one bad reading
            // (noise, voltage sag under TX, loose wire) must not brick us.
            if (battCritStreak >= BATT_CRIT_STREAK) {
                LOGE("BATT", "Critical sustained - forcing sleep");
                showErrorOverlay("Battery Critical!", TFT_RED);
                delay(2000);
                enterDeepSleep();
                return;
            }
        }
    }

    // Display dimming - only when nothing playing
    if (!displayDimmed && !isPlaying && millis() - lastActivity > DIM_TIMEOUT_MS) {
        dimDisplay();
    }
    if (displayDimmed && isPlaying) {
        wakeDisplay();
    }

    // Inactivity sleep - skip on USB power (only sleep on battery).
    // When battery is low, drop the timeout from 5 min to 1 min so we
    // don't sit idle burning power while close to BMS cutoff.
    if (!onUSBPower && !isPlaying) {
        unsigned long sleepTimeout = SLEEP_TIMEOUT_MS;
        if (batteryV > 0.5f && batteryV < BATT_LOW_V) {
            sleepTimeout = BATT_LOW_SLEEP_TIMEOUT_MS;
        }
        if (millis() - lastActivity > sleepTimeout) {
            enterDeepSleep();
        }
    }
}
