#include "wifi_transport.h"
#include "wifi_config.h"
#include <WiFi.h>
#include <ESPmDNS.h>
#include <lwip/sockets.h>
#include <errno.h>
#include <deque>

static WiFiServer deviceServer(8766, 1);
static WiFiClient deviceClient;
static bool listening = false, authenticated = false;
static uint32_t acceptedAt = 0, lastRetry = 0;
static String incomingLine;
static std::deque<String> outgoing;
static size_t outgoingOffset = 0, queuedBytes = 0;
static uint32_t lastProgress = 0;
static uint32_t queuedAt = 0;

static void clearOutput() { outgoing.clear(); outgoingOffset = queuedBytes = 0; }
static void pumpOutput() {
  if (!deviceClient.connected()) { clearOutput(); return; }
  for (unsigned budget=0; budget<8 && !outgoing.empty(); ++budget) {
    // Coalesce JSON chunks into full TCP segments; tiny NODELAY packets trigger
    // delayed ACK stalls on phone hotspots. Do not delay control by >8 ms.
    if (queuedBytes<1460 && millis()-queuedAt<8) break;
    String batch; batch.reserve(4096);
    bool first=true;
    for (const String &packet:outgoing) {
      size_t offset=first?outgoingOffset:0; first=false;
      size_t length=min(packet.length()-offset,size_t(4096-batch.length()));
      batch.concat(packet.c_str()+offset,length);
      if (batch.length()>=4096) break;
    }
    int sent=send(deviceClient.fd(),batch.c_str(),batch.length(),MSG_DONTWAIT);
    if (sent>0) {
      queuedBytes-=sent; lastProgress=millis();
      size_t consumed=sent;
      while (consumed && !outgoing.empty()) {
        size_t remaining=outgoing.front().length()-outgoingOffset;
        if (consumed>=remaining) { consumed-=remaining; outgoing.pop_front(); outgoingOffset=0; }
        else { outgoingOffset+=consumed; consumed=0; }
      }
    } else if (sent<0 && errno!=EAGAIN && errno!=EWOULDBLOCK && errno!=EINTR) {
      deviceClient.stop(); authenticated=false; clearOutput(); return;
    } else break; // Backpressure: return to actuator/UART work, never drop a partial line.
  }
  if (!outgoing.empty() && millis()-lastProgress>20000) {
    deviceClient.stop(); authenticated=false; clearOutput();
  }
}

bool wiFiTransportBusy() { return authenticated && queuedBytes>0; }
bool wiFiTransportBacklog() { return authenticated && queuedBytes>8192; }

void beginWiFiTransport() {
  incomingLine.reserve(128);
  WiFi.persistent(false);
  WiFi.setHostname("iot-elevator");
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.setSleep(false);
  WiFi.begin(IOT_WIFI_SSID, IOT_WIFI_PASSWORD);
  lastRetry = millis();
}

bool sendWiFiLine(const String &line) {
  if (!authenticated || !deviceClient.connected()) return false;
  if (queuedBytes+line.length()+1>65536) { deviceClient.stop(); authenticated=false; clearOutput(); return false; }
  if (outgoing.empty()) lastProgress=queuedAt=millis();
  outgoing.push_back(line+'\n'); queuedBytes+=line.length()+1;
  pumpOutput(); return true;
}

void pollWiFiTransport(void (*handleCommand)(const String &)) {
  pumpOutput();
  if (WiFi.status() != WL_CONNECTED) {
    if (listening) { deviceClient.stop(); deviceServer.end(); MDNS.end(); listening = false; }
    authenticated = false;
    if (millis() - lastRetry >= 15000) { lastRetry = millis(); WiFi.reconnect(); }
    return;
  }
  if (!listening) {
    deviceServer.begin(); deviceServer.setNoDelay(true);
    if (MDNS.begin("iot-elevator")) MDNS.addService("iot-elevator", "tcp", 8766);
    listening = true;
  }
  if (!deviceClient.connected()) {
    authenticated = false;
    clearOutput();
    WiFiClient next = deviceServer.accept();
    if (next) {
      deviceClient = next; deviceClient.setNoDelay(false);
      acceptedAt = millis(); incomingLine = "";
    }
  }
  if (!deviceClient.connected()) return;
  if (!authenticated && millis() - acceptedAt >= 4000) { Serial0.println("{\"type\":\"wifi_error\",\"reason\":\"auth_timeout\"}"); deviceClient.stop(); return; }
  for (unsigned budget = 0; budget < 256 && deviceClient.available(); ++budget) {
    const char value = deviceClient.read();
    if (value == '\n') {
      incomingLine.trim();
      String complete = incomingLine; incomingLine = "";
      if (!authenticated) {
        if (complete == String("AUTH ") + IOT_DEVICE_TOKEN) {
          authenticated = true;
          sendWiFiLine("{\"type\":\"transport\",\"transport\":\"wifi\",\"authenticated\":true}");
        } else { Serial0.println("{\"type\":\"wifi_error\",\"reason\":\"auth_rejected\"}"); deviceClient.stop(); }
      } else if (!complete.isEmpty()) handleCommand(complete);
    } else if (value != '\r') {
      if (incomingLine.length() < 128) incomingLine += value;
      else { Serial0.println("{\"type\":\"wifi_error\",\"reason\":\"line_too_long\"}"); deviceClient.stop(); authenticated = false; incomingLine = ""; break; }
    }
  }
}

String wiFiTelemetryFields() {
  const bool connected = WiFi.status() == WL_CONNECTED;
  String result = String(",\"wifi_connected\":") + (connected ? "true" : "false");
  result += String(",\"wifi_ssid\":\"") + IOT_WIFI_SSID + "\"";
  result += ",\"wifi_ip\":\"" + (connected ? WiFi.localIP().toString() : String("")) + "\"";
  result += ",\"wifi_rssi\":" + String(connected ? WiFi.RSSI() : 0);
  result += ",\"wifi_port\":8766,\"device_id\":\"" + WiFi.macAddress() + "\"";
  result += ",\"wifi_tx_pending\":" + String(queuedBytes);
  return result;
}
