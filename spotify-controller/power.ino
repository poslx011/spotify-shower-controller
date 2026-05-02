// ==========================================================
// power.ino - deep sleep + OTA setup
// ==========================================================
#include <ArduinoOTA.h>
#include "driver/rtc_io.h"
#include "secrets.h"
#include "state.h"
#include "logger.h"

void enterDeepSleep() {
    // Stash the smoothed battery state in RTC memory so that on wake we
    // can restore it instead of starting from a fake-full sentinel.
    // Only do this if we have a real reading (skip the cold-boot zero).
    if (batteryV > 0.5f) {
        rtcBatteryV   = batteryV;
        rtcBatteryPct = batteryPct;
    }

    tft.fillScreen(TFT_BLACK);
    tft.setTextColor(0x4208, TFT_BLACK);
    tft.setTextSize(1);
    tft.drawCentreString("Sleeping...", 160, 100, 1);
    tft.drawCentreString("Press PLAY to wake", 160, 120, 1);

    // Wait for release so we don't wake immediately from the same press
    while (digitalRead(PIN_PLAY) == LOW) delay(10);
    delay(200);

    tft.fillScreen(TFT_BLACK);
    tft.writecommand(0x28);   // ILI9341: Display OFF
    tft.writecommand(0x10);   // ILI9341: Enter sleep mode (~100uA)
    digitalWrite(PIN_BL, LOW);

    // Hold backlight LOW across deep sleep (this module's LED pin floats otherwise)
    gpio_hold_en((gpio_num_t)PIN_BL);
    gpio_deep_sleep_hold_en();

    WiFi.disconnect(true);
    WiFi.mode(WIFI_OFF);
    LOGI("SLEEP", "Deep sleep");
    esp_deep_sleep_start();
}

// Called once from setup() after WiFi is up.
void otaBegin() {
    ArduinoOTA.setHostname(HOSTNAME);
    if (strlen(SECRET_OTA_PASSWORD) > 0) {
        ArduinoOTA.setPassword(SECRET_OTA_PASSWORD);
    }
    ArduinoOTA.onStart([]() {
        tft.fillScreen(TFT_BLACK);
        tft.setTextColor(TFT_YELLOW, TFT_BLACK);
        tft.setTextSize(2);
        tft.drawCentreString("OTA Update", 160, 80, 1);
        tft.setTextSize(1);
        tft.setTextColor(0x867D, TFT_BLACK);
        tft.drawCentreString("Do not power off!", 160, 110, 1);
        tft.drawRect(40, 140, 240, 20, TFT_WHITE);
    });
    ArduinoOTA.onProgress([](unsigned int progress, unsigned int total) {
        int pct = progress / (total / 100);
        int w = (int)(236.0 * pct / 100);
        tft.fillRect(42, 142, w, 16, TFT_GREEN);
    });
    ArduinoOTA.onEnd([]() {
        tft.fillScreen(TFT_BLACK);
        tft.setTextColor(TFT_GREEN, TFT_BLACK);
        tft.setTextSize(2);
        tft.drawCentreString("Update Done!", 160, 100, 1);
        LOGI("OTA", "Complete");
    });
    ArduinoOTA.onError([](ota_error_t error) {
        LOGE("OTA", "Error: " + String(error));
    });
    ArduinoOTA.begin();
    LOGI("OTA", "Ready - upload via: " HOSTNAME ".local");
}
