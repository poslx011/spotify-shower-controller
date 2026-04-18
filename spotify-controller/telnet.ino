// ==========================================================
// telnet.ino - TelnetLogger + server (mirrors Serial -> WiFi)
//
// Connect from a client machine:
//   telnet shower-music.local
//   (or the static IP, port 23)
// ==========================================================
#include "state.h"
#include "logger.h"

// Single global log sink. Writes pass through to Serial and, when
// a client is connected, the telnet socket.
TelnetLogger Log;

size_t TelnetLogger::write(uint8_t c) {
    Serial.write(c);
    if (telnetClient && telnetClient.connected()) telnetClient.write(c);
    return 1;
}

size_t TelnetLogger::write(const uint8_t* buf, size_t size) {
    Serial.write(buf, size);
    if (telnetClient && telnetClient.connected()) telnetClient.write(buf, size);
    return size;
}

void telnetBegin() {
    telnetServer.begin();
    telnetServer.setNoDelay(true);
    LOGI("TELNET", "Log server started on port " + String(TELNET_PORT));
}

void handleTelnet() {
    // Accept a new client if none connected
    if (!telnetClient || !telnetClient.connected()) {
        WiFiClient nc = telnetServer.available();
        if (nc) {
            telnetClient = nc;
            telnetClient.println("\r\n=== Shower Music Controller ===");
            telnetClient.println("Connected to log stream.\r\n");
        }
    }
    // Discard any input from the client (read-only log stream)
    while (telnetClient && telnetClient.available()) telnetClient.read();
}
