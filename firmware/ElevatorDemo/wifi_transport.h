#pragma once
#include <Arduino.h>

void beginWiFiTransport();
void pollWiFiTransport(void (*handleCommand)(const String &));
bool sendWiFiLine(const String &line);
String wiFiTelemetryFields();
bool wiFiTransportBusy();
bool wiFiTransportBacklog();
