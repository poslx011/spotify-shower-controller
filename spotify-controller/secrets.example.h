// ==========================================================
// secrets.example.h - template for secrets.h
// Copy this file to secrets.h and fill in your own values.
//   cp secrets.example.h secrets.h
// secrets.h is gitignored so your credentials never hit the repo.
// ==========================================================
#pragma once

// -- WiFi ---------------------------------------------------
#define SECRET_WIFI_SSID     "YOUR_SSID"
#define SECRET_WIFI_PASSWORD "YOUR_WIFI_PASSWORD"

// -- Spotify ------------------------------------------------
// 1. Create an app at https://developer.spotify.com/dashboard
// 2. Add redirect URI: http://localhost:8888/callback
// 3. Copy CLIENT_ID and CLIENT_SECRET here
// 4. Run: python3 get_token.py  (in project root) to get REFRESH_TOKEN
#define SECRET_CLIENT_ID     "YOUR_SPOTIFY_CLIENT_ID"
#define SECRET_CLIENT_SECRET "YOUR_SPOTIFY_CLIENT_SECRET"
#define SECRET_REFRESH_TOKEN "YOUR_SPOTIFY_REFRESH_TOKEN"

// -- OTA password (optional; leave blank to disable) --------
#define SECRET_OTA_PASSWORD  ""
