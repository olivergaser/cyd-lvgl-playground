// Minimal WiFi connect test for the ESP32-2432S028R (CYD).
// Watch the Serial Monitor at 115200 baud.

#include <WiFi.h>
#include "wifi_secrets.h"

const char *statusName(wl_status_t status) {
  switch (status) {
    case WL_IDLE_STATUS:     return "IDLE_STATUS";
    case WL_NO_SSID_AVAIL:   return "NO_SSID_AVAIL";
    case WL_SCAN_COMPLETED:  return "SCAN_COMPLETED";
    case WL_CONNECTED:       return "CONNECTED";
    case WL_CONNECT_FAILED:  return "CONNECT_FAILED";
    case WL_CONNECTION_LOST: return "CONNECTION_LOST";
    case WL_DISCONNECTED:    return "DISCONNECTED";
    default:                 return "UNKNOWN";
  }
}

void setup() {
  Serial.begin(115200);
  delay(1000);

  Serial.println();
  Serial.print("Verbinde mit WLAN: ");
  Serial.println(WIFI_SSID);

  WiFi.mode(WIFI_STA);
  WiFi.disconnect(true);
  delay(200);

  Serial.println("Scanne Netzwerke...");
  int n = WiFi.scanNetworks();
  Serial.print("Gefundene Netzwerke: ");
  Serial.println(n);
  for (int i = 0; i < n; i++) {
    Serial.print("  ");
    Serial.print(WiFi.SSID(i));
    Serial.print(" | RSSI=");
    Serial.print(WiFi.RSSI(i));
    Serial.print(" | ch=");
    Serial.print(WiFi.channel(i));
    Serial.print(" | enc=");
    Serial.println((int)WiFi.encryptionType(i));
  }
  WiFi.scanDelete();

  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  unsigned long start = millis();
  wl_status_t lastStatus = (wl_status_t)-1;

  while (millis() - start < 30000) {
    wl_status_t status = WiFi.status();
    if (status != lastStatus) {
      Serial.print("[");
      Serial.print(millis() - start);
      Serial.print(" ms] status = ");
      Serial.print((int)status);
      Serial.print(" (");
      Serial.print(statusName(status));
      Serial.println(")");
      lastStatus = status;
    }
    if (status == WL_CONNECTED) break;
    delay(200);
  }

  if (WiFi.status() == WL_CONNECTED) {
    Serial.println();
    Serial.println("=== WLAN verbunden! ===");
    Serial.print("IP-Adresse: ");
    Serial.println(WiFi.localIP());
    Serial.print("RSSI: ");
    Serial.println(WiFi.RSSI());
    Serial.print("BSSID: ");
    Serial.println(WiFi.BSSIDstr());
    Serial.print("Kanal: ");
    Serial.println(WiFi.channel());
  } else {
    Serial.println();
    Serial.print("=== WLAN Verbindung fehlgeschlagen, letzter Status: ");
    Serial.print(statusName(WiFi.status()));
    Serial.println(" ===");
  }
}

void loop() {
  delay(5000);
  Serial.print("Status: ");
  Serial.print(statusName(WiFi.status()));
  Serial.print(" | verbunden = ");
  Serial.println(WiFi.status() == WL_CONNECTED ? "ja" : "nein");
}
