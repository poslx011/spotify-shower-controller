// ==========================================================
// spotify.ino - Spotify Web API client
//
// All HTTP flows (auth, track fetch, transport commands,
// volume) go through spotifyRequest(). It handles: persistent
// TLS, Authorization header, status line, Content-Length vs
// chunked, 401 -> token-refresh -> retry-once, timeouts.
//
// Album art has its own download path (one-shot TLS, arbitrary
// host) in downloadAndDrawArt().
// ==========================================================
#include <ArduinoJson.h>
#include <TJpg_Decoder.h>
#include <Preferences.h>
#include <esp_task_wdt.h>
#include "secrets.h"
#include "state.h"
#include "logger.h"

// Read the effective refresh token: portal-saved value wins over secrets.h.
static String effectiveRefreshToken() {
    Preferences p;
    p.begin("shower", true);
    String t = p.getString("sp_refresh", SECRET_REFRESH_TOKEN);
    p.end();
    return t;
}

// defined in display.ino
extern void onArtUpdated();
extern void onArtPending();

// ==========================================================
// Unified HTTP to api.spotify.com over the persistent TLS client
// (SpotifyResp is declared in state.h so the Arduino preprocessor
// can generate prototypes without complaining.)
// ==========================================================

// Ensure the persistent TLS session is up. Creates on first call,
// reuses across requests (avoids expensive handshakes every poll).
void ensureSpotifyConnection() {
    if (spotifyClient.connected()) return;
    LOGD("API", "New TLS connection...");
    unsigned long t = millis();
    spotifyClient.setInsecure();
    if (!spotifyClient.connect(SPOTIFY_HOST, SPOTIFY_PORT)) {
        LOGE("API", "Connect failed");
        return;
    }
    LOGI("API", "TLS connected in " + String(millis() - t) + " ms");
}

void drainResponse() {
    unsigned long timeout = millis();
    while (spotifyClient.connected() && millis() - timeout < 500) {
        if (spotifyClient.available()) { spotifyClient.read(); timeout = millis(); }
        else delay(1);
    }
}

// Low-level: send request, read status + headers + body. No retry.
static SpotifyResp doRequest(const String& method, const String& path,
                             const String& body, unsigned long bodyTimeoutMs) {
    SpotifyResp r;
    ensureSpotifyConnection();
    if (!spotifyClient.connected()) {
        showErrorOverlay("Spotify Unreachable", TFT_RED);
        return r;
    }

    // Request line + headers
    spotifyClient.println(method + " " + path + " HTTP/1.1");
    spotifyClient.println("Host: " SPOTIFY_HOST);
    if (accessToken.length()) {
        spotifyClient.println("Authorization: Bearer " + accessToken);
    }
    if (body.length() > 0) {
        spotifyClient.println("Content-Length: " + String(body.length()));
    } else {
        spotifyClient.println("Content-Length: 0");
    }
    spotifyClient.println("Connection: keep-alive");
    spotifyClient.println();
    if (body.length() > 0) spotifyClient.print(body);

    // Status line
    unsigned long timeout = millis();
    String statusLine;
    while (spotifyClient.connected() && millis() - timeout < 3000) {
        if (spotifyClient.available()) {
            statusLine = spotifyClient.readStringUntil('\n');
            break;
        }
    }
    LOGD("API", statusLine);
    if (statusLine.length() < 12) return r;  // garbled / disconnected
    // "HTTP/1.1 NNN Reason"
    int sp1 = statusLine.indexOf(' ');
    if (sp1 > 0) r.status = statusLine.substring(sp1 + 1, sp1 + 4).toInt();

    // Headers
    int  contentLen = -1;
    bool chunked    = false;
    while (spotifyClient.connected()) {
        String line = spotifyClient.readStringUntil('\n');
        if (line == "\r") break;
        String lower = line; lower.toLowerCase();
        if (lower.startsWith("content-length:")) contentLen = lower.substring(16).toInt();
        if (lower.indexOf("chunked") >= 0)       chunked = true;
    }

    // Body
    char readBuf[512];
    if (contentLen == 0) {
        // no body - done (e.g. 204)
    } else if (contentLen > 0) {
        r.body.reserve(contentLen + 1);
        unsigned long t = millis();
        while ((int)r.body.length() < contentLen && millis() - t < bodyTimeoutMs) {
            if (spotifyClient.available()) {
                int toRead = min((int)(contentLen - r.body.length()), (int)sizeof(readBuf));
                int got    = spotifyClient.read((uint8_t*)readBuf, toRead);
                if (got > 0) { r.body.concat(readBuf, got); t = millis(); }
            }
            esp_task_wdt_reset();  // don't panic during slow TLS reads
        }
    } else if (chunked) {
        r.body.reserve(4096);
        unsigned long t = millis();
        while (spotifyClient.connected() && millis() - t < bodyTimeoutMs) {
            String sz = spotifyClient.readStringUntil('\n');
            sz.trim();
            int chunkSize = (int)strtol(sz.c_str(), NULL, 16);
            if (chunkSize == 0) { spotifyClient.readStringUntil('\n'); break; }
            int got = 0;
            while (got < chunkSize) {
                unsigned long ct = millis();
                while (!spotifyClient.available() && millis() - ct < 2000) delay(1);
                int toRead = min(chunkSize - got, (int)sizeof(readBuf));
                int n      = spotifyClient.read((uint8_t*)readBuf, toRead);
                if (n > 0) { r.body.concat(readBuf, n); got += n; }
                esp_task_wdt_reset();
            }
            spotifyClient.readStringUntil('\n');  // trailing CRLF after chunk
            t = millis();
        }
    } else {
        // unknown length - drain briefly
        drainResponse();
    }
    return r;
}

// Public: issue a Spotify API request. Refreshes token and retries once on 401.
// `method` e.g. "GET"/"POST"/"PUT"; `path` is the absolute API path.
SpotifyResp spotifyRequest(const String& method, const String& path,
                           const String& body = "", bool allowRetry = true) {
    SpotifyResp r = doRequest(method, path, body, 5000);

    if (r.status == 401 && allowRetry) {
        LOGW("API", "401 - refreshing token and retrying");
        spotifyClient.stop();
        refreshAccessToken();
        r = doRequest(method, path, body, 5000);
    }
    if (r.status == 403) {
        showErrorOverlay("Spotify: Forbidden", TFT_RED);
    } else if (r.status == 502 || r.status == 503) {
        showErrorOverlay("Spotify: Server Error", TFT_RED);
    }
    return r;
}

// ==========================================================
// Auth
// ==========================================================
void refreshAccessToken() {
    if (lastAuthAttempt > 0 && millis() - lastAuthAttempt < AUTH_COOLDOWN_MS) {
        LOGD("AUTH", "Cooldown active, skipping");
        return;
    }
    lastAuthAttempt = millis();

    // Reuse spotifyClient so we don't run two TLS sessions in parallel.
    if (spotifyClient.connected()) spotifyClient.stop();

    LOGD("AUTH", "Free heap: " + String(ESP.getFreeHeap()) + " bytes");

    if (WiFi.status() != WL_CONNECTED) {
        LOGE("AUTH", "WiFi not connected");
        showErrorOverlay("WiFi Disconnected", TFT_RED);
        return;
    }

    spotifyClient.setInsecure();
    if (!spotifyClient.connect(SPOTIFY_AUTH_HOST, 443)) {
        LOGE("AUTH", "Connect failed");
        showErrorOverlay("Auth Server Unreachable", TFT_RED);
        return;
    }
    LOGD("AUTH", "Connected to " SPOTIFY_AUTH_HOST);

    String creds   = String(SECRET_CLIENT_ID) + ":" + String(SECRET_CLIENT_SECRET);
    String encoded = base64Encode(creds);
    String body    = "grant_type=refresh_token&refresh_token=" + effectiveRefreshToken();

    spotifyClient.println("POST /api/token HTTP/1.1");
    spotifyClient.println("Host: " SPOTIFY_AUTH_HOST);
    spotifyClient.println("Authorization: Basic " + encoded);
    spotifyClient.println("Content-Type: application/x-www-form-urlencoded");
    spotifyClient.println("Content-Length: " + String(body.length()));
    spotifyClient.println("Connection: close");
    spotifyClient.println();
    spotifyClient.println(body);

    while (spotifyClient.connected()) {
        if (spotifyClient.readStringUntil('\n') == "\r") break;
    }
    String resp = spotifyClient.readString();
    spotifyClient.stop();  // drop auth host; next request reconnects to api host

    StaticJsonDocument<1024> doc;
    DeserializationError err = deserializeJson(doc, resp);
    if (err || !doc.containsKey("access_token")) {
        LOGE("AUTH", "Token refresh failed: " + String(err.c_str()));
        LOGE("AUTH", "Response: " + resp.substring(0, 200));
        showErrorOverlay("Token Refresh Failed", TFT_RED);
        return;
    }
    accessToken    = String((const char*)doc["access_token"]);
    tokenRefreshed = millis();
    LOGI("AUTH", "Token refreshed");
}

// ==========================================================
// Now-playing fetch
// ==========================================================
void fetchCurrentTrack() {
    if (accessToken.length() == 0) { refreshAccessToken(); return; }

    SpotifyResp r = spotifyRequest("GET", "/v1/me/player/currently-playing");
    if (r.status != 200 && r.status != 204) {
        LOGW("TRACK", "Unexpected status: " + String(r.status));
        return;
    }

    if (r.body.length() < 10) {
        if (currentTrack != "Nothing playing") {
            currentTrack  = "Nothing playing";
            currentArtist = "";
            currentAlbum  = "";
            currentArtUrl = "";
            isPlaying     = false;
            redraw();
        }
        return;
    }

    DynamicJsonDocument doc(8192);
    if (deserializeJson(doc, r.body)) {
        LOGE("TRACK", "JSON parse failed");
        return;
    }

    String track   = doc["item"]["name"]              | "Unknown";
    String artist  = doc["item"]["artists"][0]["name"] | "Unknown";
    String album   = doc["item"]["album"]["name"]      | "";
    bool   playing = doc["is_playing"]                 | false;
    unsigned long prog = doc["progress_ms"] | 0UL;
    unsigned long dur  = doc["duration_ms"] | 0UL;

    if (currentVolume < 0 && doc.containsKey("device")) {
        currentVolume = doc["device"]["volume_percent"] | 50;
        LOGI("VOL", "Device volume: " + String(currentVolume) + "%");
    }

    // Pick 300x300 image (index 1) if available
    String artUrl = "";
    JsonArray images = doc["item"]["album"]["images"];
    if (images.size() >= 2)      artUrl = images[1]["url"].as<String>();
    else if (images.size() > 0)  artUrl = images[0]["url"].as<String>();

    progressMs        = prog;
    durationMs        = dur;
    progressUpdatedAt = millis();

    bool trackChanged = (track != currentTrack || artist != currentArtist);
    bool stateChanged = (playing != isPlaying);
    bool artChanged   = (artUrl != currentArtUrl && artUrl.length() > 0);

    currentTrack  = track;
    currentArtist = artist;
    currentAlbum  = album;
    isPlaying     = playing;

    if (artChanged) {
        currentArtUrl = artUrl;
        onArtPending();              // placeholder + drop stale buffer
        downloadAndDrawArt(artUrl);  // fills artBuf, calls onArtUpdated() on success
    }
    if (trackChanged || stateChanged || artChanged) {
        redraw();
    }
    drawProgressBar();
}

// ==========================================================
// Volume
// ==========================================================
void fetchCurrentVolume() {
    SpotifyResp r = spotifyRequest("GET", "/v1/me/player");
    if (r.status != 200 || r.body.length() == 0) return;

    DynamicJsonDocument doc(4096);
    if (!deserializeJson(doc, r.body) && doc.containsKey("device")) {
        currentVolume = doc["device"]["volume_percent"] | 50;
        LOGI("VOL", "Fetched " + String(currentVolume) + "%");
    }
}

void spotifyVolume(int pct) {
    spotifyCommand("/v1/me/player/volume?volume_percent=" + String(pct), "PUT");
}

// ==========================================================
// Transport commands (play/pause/next/prev/volume)
// ==========================================================
void spotifyCommand(const String& endpoint, const String& method) {
    LOGI("API", method + " " + endpoint);
    spotifyRequest(method, endpoint);
}

// ==========================================================
// Album art download - one-shot TLS to scdn.co (not api host)
// ==========================================================
void downloadAndDrawArt(const String& url) {
    if (!artBuf) {
        LOGW("ART", "No buffer - skipping (malloc failed at boot)");
        return;
    }

    // Two simultaneous TLS sessions (spotifyClient + art CDN) can exhaust
    // heap and make the second connect() fail. Release the persistent API
    // connection first; ensureSpotifyConnection() re-opens it next poll.
    if (spotifyClient.connected()) spotifyClient.stop();

    LOGI("ART", "Downloading... (heap=" + String(ESP.getFreeHeap()) + " free)");

    String stripped = url.substring(8);  // strip "https://"
    int slashIdx = stripped.indexOf('/');
    String host = stripped.substring(0, slashIdx);
    String path = stripped.substring(slashIdx);

    WiFiClientSecure client;
    client.setInsecure();
    if (!client.connect(host.c_str(), 443)) {
        LOGE("ART", "Connect failed (host=" + host +
                     ", heap=" + String(ESP.getFreeHeap()) + ")");
        client.stop();
        return;
    }

    client.println("GET " + path + " HTTP/1.1");
    client.println("Host: " + host);
    client.println("Connection: close");
    client.println();

    uint32_t contentLength = 0;
    while (client.connected()) {
        String line = client.readStringUntil('\n');
        line.toLowerCase();
        if (line.startsWith("content-length:")) contentLength = line.substring(16).toInt();
        if (line == "\r") break;
    }
    LOGD("ART", "Size: " + String(contentLength) + " bytes");

    if (contentLength == 0 || contentLength > ART_BUF_SIZE) {
        LOGW("ART", "Skip - Content-Length=" + String(contentLength) +
                    " (buf=" + String(ART_BUF_SIZE) + ")");
        client.stop();
        return;
    }

    artBufLen = 0;
    unsigned long timeout = millis();
    while (artBufLen < contentLength && millis() - timeout < 10000) {
        if (client.available()) {
            int bytesRead = client.read(artBuf + artBufLen,
                              min((size_t)(contentLength - artBufLen), (size_t)512));
            if (bytesRead > 0) { artBufLen += bytesRead; timeout = millis(); }
        }
        esp_task_wdt_reset();  // art download can take 3-8s - keep WDT happy
    }
    client.stop();
    LOGI("ART", "Got " + String(artBufLen) + " bytes");

    if (artBufLen > 100) {
        onArtUpdated();
    }
}

// ==========================================================
// Base64 (used for Basic auth on /api/token)
// Pure function - testable.
// ==========================================================
String base64Encode(const String& input) {
    const char* b = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    String out;
    int val = 0, valb = -6;
    for (unsigned char c : input) {
        val = (val << 8) + c;
        valb += 8;
        while (valb >= 0) {
            out += b[(val >> valb) & 0x3F];
            valb -= 6;
        }
    }
    if (valb > -6) out += b[((val << 8) >> (valb + 8)) & 0x3F];
    while (out.length() % 4) out += '=';
    return out;
}
