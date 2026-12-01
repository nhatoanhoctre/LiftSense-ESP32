#pragma once

// Copy to wifi_config.h and enter your own Wi-Fi settings.
// Generate a token: python -c "import secrets; print(secrets.token_hex(24))"
// Use the same token in .local/iot-network.json as device_token.
const char* WIFI_SSID = "YOUR_WIFI_NAME";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";
const char* IOT_DEVICE_TOKEN = "REPLACE_WITH_YOUR_48_HEX_CHARACTER_TOKEN";
