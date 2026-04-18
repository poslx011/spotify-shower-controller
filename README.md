# Shower Music Controller

A fun project to see what I could do with Claude (Models: Sonnet 4.6, Opus 4.6, Opus 4.7)

A waterproof, battery-powered Spotify remote for the shower. Shows album art,
track info, and a progress bar on a 2.8" TFT; skip / play / pause / volume live
on three physical buttons. ESP32 + ILI9341, one OAuth refresh token, and a
5-minute idle deep-sleep that stretches a 1000 mAh LiPo for days.

<p align="center">
  <img src="project-images/full-build.jpeg" alt="Finished build — sealed enclosure mounted in the shower" width="600">
</p>

<p align="center">
  <img src="project-images/open-faced.jpg" alt="Open enclosure showing internal wiring and components" width="600">
</p>

---

## Features

- **Now-playing UI** — 150×150 album art, track + artist, progress bar with
  scrubbing dot, status bar (play/pause, battery, WiFi bars).
- **Three physical buttons** — single-tap skip prev/next, double-tap volume
  ±10 %, play/pause on short-press, deep sleep on PLAY long-hold (2 s).
- **Deep sleep + wake on PLAY** — ~100 µA off, wakes straight into the last
  track. Auto-sleeps after 5 minutes idle on battery.
- **Two-stage dimming** — display OFF after 30 s idle (music still playing),
  full deep-sleep after 5 min idle (only when nothing is playing).
- **Boot-time captive-portal setup** — hold PLAY for 5 s at power-on to bring
  up a SoftAP at `shower-music-setup` / `http://192.168.4.1` where you can set
  WiFi credentials and the Spotify refresh token without a reflash.
- **OTA + telnet logging** — `hostname.local` for Arduino OTA, `telnet
  shower-music.local` (port 23) for live colourless log stream.
- **NTP-synced wall-clock log timestamps** in your local timezone (POSIX TZ
  string), with a `^uptime` fallback until the first NTP sync.
- **Low-voltage protection** with hysteresis — 3 consecutive critical readings
  (~90 s) required before forcing sleep, so one noisy sample can't brick the
  device.
- **Host-unit-testable core** — `test/` builds without Arduino for the pure
  math: battery map, base64, progress math, time formatter, double-tap
  classifier.

---

## Hardware

See [`docs/Shower_Music_Controller_Guide.pdf`](docs/Shower_Music_Controller_Guide.pdf)
for the full build guide (wiring diagrams, BOM, enclosure, troubleshooting). Short version:

| Part | Notes |
|---|---|
| ESP32 DevKit (WROOM-32, 30-pin) | any clone works |
| 2.8" ILI9341 TFT (SPI, no touch) | 320×240, backlight on GPIO 32 via onboard transistor |
| 3× momentary pushbuttons | PREV=13, PLAY=27, NEXT=14 |
| 1000 mAh LiPo + TP4056 charger + protection | or similar |
| MT3608 boost converter (3.7→5 V) | to feed VIN; the ESP's LDO handles 3.3 V |
| 2× 100 kΩ resistors | battery voltage divider into GPIO 33 |
| USB-C charge port breakout | for topping up |

Pin map lives in `spotify-controller/config.h` — edit there if you use
different GPIOs.

---

## Firmware build

### 1. Arduino IDE setup

- Board manager: **ESP32 by Espressif** (2.0.x or 3.x both work)
- Board: **ESP32 Dev Module**
- Libraries (via Library Manager):
  - `TFT_eSPI`
  - `TJpg_Decoder`
  - `ArduinoJson`
- Configure `TFT_eSPI`'s `User_Setup.h` (or use a `User_Setup_Select.h` entry)
  for an ILI9341 on the SPI pins you wired.

### 2. Credentials

Create a Spotify app at <https://developer.spotify.com/dashboard> and add
`http://127.0.0.1:8888/callback` as a redirect URI. Then generate a refresh
token using the helper script:

```bash
cd scripts
pip install -r requirements.txt
export SPOTIFY_CLIENT_ID=...
export SPOTIFY_CLIENT_SECRET=...
python3 get_token.py
# open the printed AUTH_URL, approve, come back
# refresh token prints to stdout and is written to .refresh_token at repo root
```

See [`scripts/README.md`](scripts/README.md) for full details on all scripts.

Copy the credential template and fill it in:

```bash
cp spotify-controller/secrets.example.h spotify-controller/secrets.h
$EDITOR spotify-controller/secrets.h
```

`secrets.h` is gitignored — it will never be committed.

### 3. Edit `config.h` for your network

- `STATIC_IP_OCTETS` / `STATIC_GATEWAY` / `STATIC_SUBNET` / `STATIC_DNS`
  (comment out `#define USE_STATIC_IP 1` to use DHCP instead)
- `TIMEZONE` — POSIX TZ string; examples are listed in the file
- `HOSTNAME` — mDNS name used for OTA + telnet

### 4. Flash

Open `spotify-controller/spotify-controller.ino`, pick the right port, Upload.
First serial log should show:

```
Shower Music Controller
Art buffer: 90000 bytes allocated
[WIFI] Connecting to <your-ssid>
[WIFI] Connected in 420 ms
[WIFI] IP: 192.168.1.200     <-- your static IP (set STATIC_IP_OCTETS in config.h, or disable USE_STATIC_IP for DHCP)
[TELNET] Log server started on port 23
[OTA] Ready - upload via: shower-music.local
[BOOT] Ready!
```

Subsequent uploads can go over WiFi via Arduino OTA (Tools → Port picks up the
device once it's on the network).

---

## Daily use

- **Short-press PLAY** — play/pause
- **Long-press PLAY (2 s)** — deep sleep
- **Single-tap PREV/NEXT** — skip
- **Double-tap PREV/NEXT** — volume −10 / +10
- **Long-press PLAY at boot (5 s)** — open WiFi/token setup portal
- **Live logs:** `telnet shower-music.local`
- **OTA reflash:** Arduino IDE → Tools → Port → `shower-music at ...`

---

## Boot portal reset

If you're moving houses or rotating a Spotify token, the portal is the fast
path:

1. Power off.
2. Hold **PLAY** while powering on. Keep holding 5+ seconds.
3. TFT shows `Setup Mode` + SoftAP SSID + URL.
4. Join `shower-music-setup` on phone/laptop.
5. Open `http://192.168.4.1`, fill in the form, click **Save & reboot**.

Portal values are stored in ESP32 Preferences (NVS) and override the
compiled-in `secrets.h` values without another flash. Use *Clear saved
credentials* to fall back to the compiled defaults.

---

## Repo layout

```
spotify-shower-controller/
├── README.md                       this file
├── LICENSE                         MIT
├── docs/                           generated reference documents
│   ├── Shower_Music_Controller_Guide.pdf  full build guide
│   └── breadboard_wiring.jpg       annotated wiring diagram
├── project-images/                 build photos + reference images
│   ├── full-build.jpeg             finished enclosure
│   ├── open-faced.jpg              internal wiring
│   ├── arduino_pinout.jpeg         ESP32 DevKit pinout reference
│   └── charge_port_pinout.jpeg     USB-C breakout wiring
├── scripts/                        developer tools (run on your computer)
│   ├── README.md                   how to install and run each script
│   ├── requirements.txt            pip dependencies
│   ├── get_token.py                Spotify OAuth flow → refresh token
│   ├── shower_remote_guide.py      regenerates docs/Shower_Music_Controller_Guide.pdf
│   └── breadboard_diagram.py       regenerates docs/breadboard_wiring.jpg
├── spotify-controller/             Arduino sketch (flashed to ESP32)
│   ├── spotify-controller.ino      setup/loop + globals
│   ├── config.h                    pins, timings, layout, TZ
│   ├── secrets.example.h           template -> copy to secrets.h (gitignored)
│   ├── state.h                     shared extern declarations
│   ├── logger.h                    LOGI/LOGW/LOGE/LOGD with NTP timestamps
│   ├── battery.ino                 ADC sample, smoothing, hysteresis
│   ├── buttons.ino                 non-blocking debounce + double-tap
│   ├── display.ino                 redraw(), dim/wake, marquee, overlays
│   ├── persist.ino                 Preferences (NVS) wrapper
│   ├── power.ino                   deep sleep + OTA
│   ├── spotify.ino                 Spotify Web API client
│   ├── telnet.ino                  WiFi log sink
│   └── web_config.ino              boot-time SoftAP config portal
├── test/                           host unit tests (no Arduino needed)
│   ├── Makefile                    `make test` in this dir
│   ├── core.h                      pure math extracted from firmware
│   └── test_core.cpp               assertions
```

---

## Host tests

```bash
cd test
make test
```

Tests cover battery % mapping, mm:ss formatter, base64 encoder, progress-bar
fill math, and the double-tap classifier. If you touch the firmware copies
of any of those functions, update `core.h` to match and re-run.

---

## Troubleshooting

A full troubleshooting matrix (18 rows) is in the PDF guide. Common hits:

- **Reboot loop on battery but works on USB** — almost always a bad solder
  joint on the boost converter ground or VIN. Reading 1.5 V with a multimeter
  instead of 4 V is a telltale sign (high-resistance joint acting as a voltage
  divider against the meter's input impedance).
- **Album art shows "Connect failed"** — low heap from simultaneous TLS
  sessions. The firmware closes the API TLS client before opening the art CDN
  client to avoid this; if you still see it, check free heap in the logs.
- **Battery % jumps around** — WiFi TX couples into the ADC. The firmware
  averages 64 samples, low-passes with α=0.08, and applies ±2 % display
  hysteresis. Tune in `config.h`.
- **Blank screen after wake from deep sleep** — fixed in `setup()` by an
  unconditional `redraw()` after the initial fetch.

---

## Licence

MIT — see `LICENSE`.
