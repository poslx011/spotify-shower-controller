// ==========================================================
// battery.ino - ADC sampling + percentage mapping
// The pure percentage math is unit-testable (see test/).
// ==========================================================
#include "state.h"
#include "logger.h"

// Pure function (no hardware calls). Testable on host.
// Linear map from BATT_EMPTY_V..BATT_FULL_V to 0..100.
int batteryPercent(float volts) {
    float denom = BATT_FULL_V - BATT_EMPTY_V;
    if (denom <= 0) return 0;
    int pct = (int)((volts - BATT_EMPTY_V) / denom * 100.0f);
    if (pct < 0)   pct = 0;
    if (pct > 100) pct = 100;
    return pct;
}

void readBattery() {
    // Average N readings to smooth ADC noise (ESP32 ADC is noisy during WiFi TX).
    // analogReadMilliVolts() applies the per-chip eFuse calibration curve, so it
    // accounts for ESP32's known non-linearity AND the actual reference voltage
    // (which varies ±10% chip-to-chip). The naive (raw/4095*3.3) formula assumed
    // a linear ADC with exactly 3.3V full scale -- both wrong, with errors of
    // 5-10% at the extremes. Confirmed against multimeter: this matches reality.
    long sum_mv = 0;
    for (int i = 0; i < BATT_SAMPLES; i++) {
        sum_mv += analogReadMilliVolts(PIN_BATT);
        delay(2);
    }
    float reading = (sum_mv / (float)BATT_SAMPLES) / 1000.0f * 2.0f;  // mV→V, *2 for divider

    // Low-pass: new * alpha + old * (1 - alpha)
    if (batteryV > 0.5f) {
        batteryV = batteryV * (1.0f - BATT_SMOOTH_ALPHA) + reading * BATT_SMOOTH_ALPHA;
    } else {
        batteryV = reading;  // first reading, no smoothing
    }
    lastBattCheck = millis();

    // Detect USB-only power: no battery -> divider reads ~0V
    onUSBPower = (batteryV < BATT_USB_THRESHOLD_V);

    if (onUSBPower) {
        batteryPct     = 100;
        battCritStreak = 0;
        LOGD("BATT", "USB power (no battery detected, V=" + String(batteryV, 2) + ")");
    } else {
        // Hysteresis: only move the displayed percentage when the new value
        // differs by at least BATT_PCT_HYSTERESIS points. This prevents
        // single-digit jitter from WiFi TX noise reaching the UI.
        int newPct = batteryPercent(batteryV);
        if (abs(newPct - batteryPct) >= BATT_PCT_HYSTERESIS || batteryPct < 0) {
            batteryPct = newPct;
        }

        // Reset low warning once charged back up
        if (batteryV > BATT_LOW_V + 0.1f && battLowWarned) {
            battLowWarned = false;
            prefsSaveBattLow(false);
        }
        // Track consecutive critical readings so one blip can't sleep us
        if (batteryV <= BATT_CRIT_V) {
            battCritStreak++;
            LOGW("BATT", String(batteryV, 2) + "V critical (streak " +
                         String(battCritStreak) + "/" + String(BATT_CRIT_STREAK) + ")");
        } else {
            battCritStreak = 0;
            LOGI("BATT", String(batteryV, 2) + "V (" + String(batteryPct) + "%)");
        }
    }
}
