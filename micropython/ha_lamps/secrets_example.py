# Copy this file to secrets.py (same folder) and fill in your own values.
# secrets.py is gitignored - it never gets committed.

WIFI_SSID = "YourWifiName"
WIFI_PASSWORD = "YourWifiPassword"

# Home Assistant base URL, no trailing slash. Plain http:// is fine if your
# instance isn't behind TLS - the ESP32 doesn't need to do a TLS handshake then.
HA_URL = "http://homeassistant.local:8123"

# Profile -> Security -> Long-Lived Access Tokens -> Create Token
HA_TOKEN = "your-long-lived-access-token"
