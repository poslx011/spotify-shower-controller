// ==========================================================
// config.h - pin map, timing, display layout
// All compile-time tunables live here. No secrets. No state.
// ==========================================================
#pragma once

// -- Button pins --------------------------------------------
#define PIN_PREV 13
#define PIN_PLAY 27
#define PIN_NEXT 14

// -- Display backlight (LED pin on ILI9341 module) ----------
// Active-high. Routed through the board's onboard transistor driver.
#define PIN_BL   32

// -- Battery ADC (GPIO33 via 100K/100K voltage divider) -----
// Wire: BAT+ -> 100K -> GPIO33 -> 100K -> GND
#define PIN_BATT       33
#define BATT_FULL_V    4.2f
// EMPTY/CRIT raised from 3.0V to 3.2V to give a buffer above the LiPo
// protection IC (DW01) cutoff at ~2.4-2.5V. Hitting BMS cutoff trips the
// protection MOSFET; recovering from a tripped BMS sometimes requires
// disconnecting the battery and direct-charging it, which is annoying.
// 3.2V leaves enough margin even with voltage sag under WiFi TX load.
#define BATT_EMPTY_V   3.2f   // displayed 0% point
#define BATT_LOW_V     3.5f   // raised from 3.3f -> warn earlier
#define BATT_CRIT_V    3.2f   // raised from 3.0f -> sleep before BMS trip
#define BATT_CHECK_MS  30000UL
// When the smoothed voltage is below BATT_LOW_V (and the device is on
// battery), drop the idle-sleep timeout from SLEEP_TIMEOUT_MS down to this
// shorter value so a low battery doesn't sit idle burning power for 5 min.
#define BATT_LOW_SLEEP_TIMEOUT_MS  60000UL  // 1 min idle when battery low
// Anything under this is interpreted as "no battery - USB only".
// A real LiPo + BMS never reads below ~2.8 V; the BMS cuts off first.
// So <2.5 V = disconnected / BMS-tripped / loose - do NOT force-sleep.
#define BATT_USB_THRESHOLD_V 2.5f
#define BATT_SMOOTH_ALPHA    0.08f  // low-pass weight for new reading (was 0.3).
                                   // Lower = slower but immune to WiFi TX ADC noise.
                                   // Time constant ~4 min at 30s check interval.
#define BATT_SAMPLES         64    // ADC samples averaged per reading (was 32)
#define BATT_PCT_HYSTERESIS  2     // min % change required to update displayed value
// Require this many consecutive critical readings before forcing sleep.
// At BATT_CHECK_MS = 30 s, 3 readings = 90 s of sustained low voltage.
// Prevents a single noisy sample from irreversibly shutting the device down.
#define BATT_CRIT_STREAK     3

// -- Timing -------------------------------------------------
#define LONG_PRESS_MS       2000UL
#define SLEEP_TIMEOUT_MS    300000UL  // 5 min idle -> deep sleep
#define DIM_TIMEOUT_MS      30000UL   // 30 s idle -> display off
#define DOUBLE_TAP_MS       300UL
#define BTN_DEBOUNCE_MS     30UL
#define POLL_MS             8000UL    // Spotify API poll
#define TOKEN_LIFE_MS       3000000UL // 50 min (tokens last 60)
#define AUTH_COOLDOWN_MS    30000UL   // min gap between token refresh attempts
#define ERROR_DISPLAY_MS    3000UL
#define MARQUEE_SPEED_MS    75UL
#define MARQUEE_STEP_PX     2
#define MARQUEE_PAUSE_MS    1500UL
#define WATCHDOG_TIMEOUT_S  30        // esp_task_wdt timeout (seconds)
#define WIFI_CONNECT_TIMEOUT_MS 15000UL

// -- Spotify ------------------------------------------------
#define SPOTIFY_HOST "api.spotify.com"
#define SPOTIFY_AUTH_HOST "accounts.spotify.com"
#define SPOTIFY_PORT 443

// -- Display layout (320x240 landscape) ---------------------
#define SCREEN_W      320
#define SCREEN_H      240
#define ART_DISPLAY   150
#define ART_X         ((SCREEN_W - ART_DISPLAY) / 2)
#define ART_Y         24
#define TRACK_Y       178
#define ARTIST_Y      198
#define BAR_TIME_Y    213
#define BAR_X         42
#define BAR_W         236
#define BAR_H         6
#define BTN_Y         228

// -- Album art buffer ---------------------------------------
// Spotify 300x300 JPEGs are usually 25-50 KB, but detailed / high-bitrate
// album art occasionally pushes 60-80 KB. 90 KB leaves headroom without
// starving heap (ESP32 has ~300 KB DRAM; this lives in BSS).
#define ART_BUF_SIZE 90000

// -- Static IP (comment out USE_STATIC_IP to use DHCP instead) --------------
// Set these to match your home network. To find a free address:
//   - Check your router's admin page (usually 192.168.1.1 or 10.0.0.1)
//     for the DHCP range, then pick an IP outside that range.
//   - Or: connect once with DHCP (comment out USE_STATIC_IP), read the
//     assigned IP from the serial log "[WIFI] IP: x.x.x.x", then set it here.
// STATIC_GATEWAY and STATIC_DNS are typically your router's IP.
#define USE_STATIC_IP 1
#define STATIC_IP_OCTETS     192, 168, 1, 200  // <-- change to a free IP on your network
#define STATIC_GATEWAY       192, 168, 1, 1    // <-- your router's IP
#define STATIC_SUBNET        255, 255, 255, 0
#define STATIC_DNS           192, 168, 1, 1    // <-- your router's IP (usually same as gateway)

// -- Network host name (mDNS) -------------------------------
#define HOSTNAME "shower-music"

// -- Timezone -----------------------------------------------
// POSIX tz string. Find yours at:
// https://github.com/nayarsystems/posix_tz_db/blob/master/zones.csv
// Examples:
//   US Eastern:  "EST5EDT,M3.2.0,M11.1.0"
//   US Central:  "CST6CDT,M3.2.0,M11.1.0"
//   US Mountain: "MST7MDT,M3.2.0,M11.1.0"
//   US Pacific:  "PST8PDT,M3.2.0,M11.1.0"
//   London:      "GMT0BST,M3.5.0/1,M10.5.0"
//   UTC:         "UTC0"
#define TIMEZONE   "CST6CDT,M3.2.0,M11.1.0"
#define NTP_SERVER1 "pool.ntp.org"
#define NTP_SERVER2 "time.nist.gov"

// -- Telnet log port ----------------------------------------
#define TELNET_PORT 23

// -- Web config portal --------------------------------------
// When PIN_PLAY is held at boot for this long, start captive-portal
// WiFi/Spotify config at http://192.168.4.1
#define CONFIG_PORTAL_HOLD_MS 5000UL
#define CONFIG_AP_SSID        "shower-music-setup"

