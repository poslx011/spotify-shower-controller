// ==========================================================
// persist.ino - Preferences (flash) wrapper
// Keys live under namespace "shower". Survives reboots and
// deep sleep so the volume you set last night is the volume
// you wake up to.
// ==========================================================
#include <Preferences.h>
#include "state.h"
#include "logger.h"

static Preferences prefs;
static const char* NAMESPACE = "shower";

void prefsBegin() {
    if (!prefs.begin(NAMESPACE, /*readOnly=*/false)) {
        LOGE("PREFS", "begin() failed");
    } else {
        LOGI("PREFS", "Opened namespace '" + String(NAMESPACE) + "'");
    }
}

void prefsSaveVolume(int pct) {
    // Only write if changed - NVS has a ~100k write-cycle budget
    int existing = prefs.getInt("vol", -1);
    if (existing != pct) {
        prefs.putInt("vol", pct);
        LOGD("PREFS", "Saved volume " + String(pct) + "%");
    }
}

int prefsLoadVolume(int fallback) {
    return prefs.getInt("vol", fallback);
}

void prefsSaveBattLow(bool warned) {
    bool existing = prefs.getBool("battlow", false);
    if (existing != warned) {
        prefs.putBool("battlow", warned);
    }
}

bool prefsLoadBattLow() {
    return prefs.getBool("battlow", false);
}
