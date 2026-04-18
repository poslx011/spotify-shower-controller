// ==========================================================
// web_config.ino - boot-time captive-portal config
//
// Usage: hold PLAY while booting. If held > CONFIG_PORTAL_HOLD_MS,
// the device starts a SoftAP ("shower-music-setup", open) and a
// web server at 192.168.4.1 where you can set WiFi SSID/password
// and the Spotify refresh token. Values are written to Preferences
// under keys wifi_ssid / wifi_pass / sp_refresh - read at boot
// and used instead of the secrets.h defaults if present.
//
// No WiFiManager dependency - plain WebServer to keep the build
// self-contained.
// ==========================================================
#include <WebServer.h>
#include <Preferences.h>
#include "driver/rtc_io.h"
#include "state.h"
#include "logger.h"

static WebServer portalServer(80);

// -- HTML form ----------------------------------------------
static const char PORTAL_HTML[] PROGMEM = R"HTML(
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Shower Music setup</title>
<style>
 body{font-family:-apple-system,sans-serif;max-width:420px;margin:40px auto;padding:0 16px;background:#111;color:#eee}
 h1{color:#1db954;font-size:22px}
 label{display:block;margin:14px 0 4px;font-size:13px;color:#aaa}
 input{width:100%;padding:10px;border:1px solid #333;border-radius:6px;background:#222;color:#fff;font-size:14px;box-sizing:border-box}
 .btn{margin-top:14px;width:100%;padding:12px;color:#fff;border:none;border-radius:6px;font-size:15px;font-weight:600;cursor:pointer}
 .primary{background:#1db954}
 .secondary{background:#333}
 .danger{background:#5a1f1f;color:#f6b0b0}
 .note{color:#888;font-size:12px;margin-top:16px;line-height:1.4}
</style></head><body>
<h1>Shower Music setup</h1>
<form method="POST" action="/save">
 <label>WiFi SSID</label>
 <input name="ssid" required>
 <label>WiFi password</label>
 <input name="pass" type="password">
 <label>Spotify refresh token (optional - leave blank to keep current)</label>
 <input name="sp_refresh" placeholder="AQD...">
 <button class="btn primary" type="submit">Save &amp; reboot</button>
</form>
<form method="POST" action="/cancel" style="margin-top:8px">
 <button class="btn secondary" type="submit">Exit without saving</button>
</form>
<form method="POST" action="/factory" onsubmit="return confirm('Clear all saved credentials? The device will fall back to the values compiled into secrets.h.')">
 <button class="btn danger" type="submit">Clear saved credentials &amp; reboot</button>
</form>
<div class="note">After saving, the device reboots and joins your network.
To re-enter this setup screen, hold PLAY for 5 seconds while powering on.</div>
</body></html>
)HTML";

static void handleRoot() {
    portalServer.send_P(200, "text/html", PORTAL_HTML);
}

static void handleSave() {
    String ssid = portalServer.arg("ssid");
    String pass = portalServer.arg("pass");
    String tok  = portalServer.arg("sp_refresh");

    Preferences p;
    p.begin("shower", false);
    if (ssid.length()) p.putString("wifi_ssid", ssid);
    if (pass.length()) p.putString("wifi_pass", pass);
    if (tok.length())  p.putString("sp_refresh", tok);
    p.end();

    LOGI("PORTAL", "Saved ssid=" + ssid + " (password/token hidden)");

    portalServer.send(200, "text/html",
        "<html><body style='font-family:sans-serif;background:#111;color:#eee;padding:40px'>"
        "<h2 style='color:#1db954'>Saved.</h2><p>Rebooting...</p></body></html>");
    delay(800);
    ESP.restart();
}

static void handleCancel() {
    LOGI("PORTAL", "Cancel - rebooting without changes");
    portalServer.send(200, "text/html",
        "<html><body style='font-family:sans-serif;background:#111;color:#eee;padding:40px'>"
        "<h2>Exiting setup.</h2><p>Rebooting...</p></body></html>");
    delay(800);
    ESP.restart();
}

static void handleFactory() {
    Preferences p;
    p.begin("shower", false);
    p.remove("wifi_ssid");
    p.remove("wifi_pass");
    p.remove("sp_refresh");
    p.end();
    LOGW("PORTAL", "Cleared saved credentials");
    portalServer.send(200, "text/html",
        "<html><body style='font-family:sans-serif;background:#111;color:#eee;padding:40px'>"
        "<h2 style='color:#f6b0b0'>Cleared.</h2>"
        "<p>Falling back to secrets.h. Rebooting...</p></body></html>");
    delay(800);
    ESP.restart();
}

// Called very early in setup(). Returns true if we launched the
// portal; in that case setup() should bail and let loop() drive
// the web server.
bool maybeLaunchConfigPortal() {
    pinMode(PIN_PLAY, INPUT_PULLUP);
    // Require PLAY to be held from the moment we check
    if (digitalRead(PIN_PLAY) != LOW) return false;

    unsigned long start = millis();
    while (digitalRead(PIN_PLAY) == LOW) {
        if (millis() - start > CONFIG_PORTAL_HOLD_MS) break;
        delay(20);
    }
    if (millis() - start < CONFIG_PORTAL_HOLD_MS) return false;

    // Long hold confirmed - start portal
    LOGI("PORTAL", "Starting config portal");

    // Backlight on so the user can see the portal instructions
    gpio_hold_dis((gpio_num_t)PIN_BL);
    pinMode(PIN_BL, OUTPUT);
    digitalWrite(PIN_BL, HIGH);

    // Bring up SoftAP BEFORE drawing the TFT so we can print the real IP.
    // Clear any prior station-mode state so WIFI_AP cleanly takes over.
    WiFi.persistent(false);
    WiFi.disconnect(true, true);
    delay(100);
    WiFi.mode(WIFI_AP);
    delay(100);
    bool apOk = WiFi.softAP(CONFIG_AP_SSID);
    delay(300);                        // let DHCP server settle
    IPAddress apIp = WiFi.softAPIP();  // usually 192.168.4.1

    LOGI("PORTAL", String("softAP ok=") + (apOk ? "1" : "0") + " ip=" + apIp.toString());

    tft.init();
    tft.setRotation(1);
    tft.invertDisplay(true);
    tft.fillScreen(TFT_BLACK);
    tft.setTextColor(TFT_CYAN, TFT_BLACK);
    tft.setTextSize(2);
    tft.drawCentreString("Setup Mode", 160, 40, 1);
    tft.setTextSize(1);
    tft.setTextColor(0x867D, TFT_BLACK);
    tft.drawCentreString("Join WiFi:", 160, 85, 1);
    tft.setTextColor(TFT_WHITE, TFT_BLACK);
    tft.drawCentreString(CONFIG_AP_SSID, 160, 100, 1);
    tft.setTextColor(0x867D, TFT_BLACK);
    tft.drawCentreString("Then open in a browser:", 160, 130, 1);
    tft.setTextColor(TFT_WHITE, TFT_BLACK);
    tft.drawCentreString("http://" + apIp.toString(), 160, 145, 1);
    if (!apOk) {
        tft.setTextColor(TFT_RED, TFT_BLACK);
        tft.drawCentreString("SoftAP failed - reboot", 160, 180, 1);
    }
    // Escape hatch displayed onscreen
    tft.setTextColor(0x4208, TFT_BLACK);
    tft.drawCentreString("(PREV hold 3s = exit)", 160, 215, 1);

    portalServer.on("/",        handleRoot);
    portalServer.on("/save",    HTTP_POST, handleSave);
    portalServer.on("/cancel",  HTTP_POST, handleCancel);
    portalServer.on("/factory", HTTP_POST, handleFactory);
    portalServer.begin();

    // Loop forever handling requests. User hits Save -> ESP.restart().
    // Physical escape: hold PREV for 3s to reboot out of the portal.
    pinMode(PIN_PREV, INPUT_PULLUP);
    unsigned long prevHeldSince = 0;
    while (true) {
        portalServer.handleClient();

        if (digitalRead(PIN_PREV) == LOW) {
            if (prevHeldSince == 0) prevHeldSince = millis();
            if (millis() - prevHeldSince >= 3000) {
                LOGI("PORTAL", "PREV long-press - exiting portal");
                tft.fillScreen(TFT_BLACK);
                tft.setTextColor(TFT_GREEN, TFT_BLACK);
                tft.setTextSize(2);
                tft.drawCentreString("Exiting...", 160, 100, 1);
                delay(500);
                ESP.restart();
            }
        } else {
            prevHeldSince = 0;
        }

        delay(5);
    }
    return true;  // unreachable
}
