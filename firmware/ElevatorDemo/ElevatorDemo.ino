#include <Arduino.h>
#include <Wire.h>
#include <esp_camera.h>
#include <driver/gpio.h>
#include <mbedtls/base64.h>
#include "wifi_transport.h"
#include "dfplayer_check.h"

#if ARDUINO_USB_CDC_ON_BOOT
#error Use USB-UART, native USB GPIO19/20 are assigned to fan/light.
#endif
constexpr int LED_PIN = 20, FAN_PIN = 19;
constexpr int LED_ON_LEVEL = LOW;
constexpr const char *VERSION = "elevator-demo-2.0.3";
static bool cameraOk = false, streaming = true, automatic = true;
static bool ledOn = false, fanOn = false, decisionValid = false;
static bool manualActive = false;
static uint32_t lastManualHeartbeat = 0;
static int people = -1, doorway = -1, rear = -1, alertTrack = 0;
static int lastSpokenTrack = 0;
static uint32_t lastDecision = 0, lastReport = 0, lastFrame = 0, lastAudio = 0, frameId = 0;
static String commandBuffer;

void handleCommand(const String &command);
void report();
void line(const String &value) { if (!sendWiFiLine(value)) Serial0.println(value); }
void ack(bool ok, const char *message) {
  line(String("{\"type\":\"ack\",\"ok\":") + (ok ? "true" : "false") + ",\"message\":\"" + message + "\"}");
}
void lightOutput(bool on) { ledOn = on; digitalWrite(LED_PIN, on ? LED_ON_LEVEL : !LED_ON_LEVEL); }
void fanOutput(bool on) { fanOn = on; digitalWrite(FAN_PIN, on ? LOW : HIGH); }
void outputs(bool occupied) { lightOutput(occupied); fanOutput(occupied); }
int rule(int total, int front, int back) {
  if (total > 5) return 3;
  if (total == 5) return 1;
  if (total > 0 && front >= 2 && back < 3) return 2;
  return 0;
}
void silence() { stopDFPlayer(); alertTrack = 0; }
void manualOutput(bool light, bool on) {
  automatic = false; decisionValid = false; manualActive = true;
  lastManualHeartbeat = millis(); silence();
  if (light) lightOutput(on); else fanOutput(on);
}
void acceptCount(int total, int front, int back) {
  people = total; doorway = front; rear = back;
  lastDecision = millis(); decisionValid = true;
  if (!automatic) return;
  outputs(total > 0);
  int next = rule(total, front, back);
  if (next != alertTrack) {
    silence(); alertTrack = next;
    if (total==0) lastSpokenTrack=0;
    if (next && (next!=lastSpokenTrack || millis()-lastAudio>=20000)) {
      playDFPlayer(next, false); lastAudio = millis(); lastSpokenTrack=next;
    }
  }
}
void report() {
  String s = String("{\"type\":\"telemetry\",\"version\":\"") + VERSION + "\",\"uptime_ms\":" + millis();
  s += ",\"camera_ok\":" + String(cameraOk ? "true" : "false");
  s += ",\"preview_active\":" + String(streaming ? "true" : "false");
  s += ",\"automatic\":" + String(automatic ? "true" : "false");
  s += ",\"manual_outputs_supported\":true,\"manual_active\":" + String(manualActive ? "true" : "false");
  s += ",\"decision_valid\":" + String(decisionValid ? "true" : "false");
  s += ",\"count\":" + String(people) + ",\"door_count\":" + doorway + ",\"rear_count\":" + rear;
  s += ",\"alert_track\":" + String(alertTrack);
  s += ",\"led_on\":" + String(ledOn ? "true" : "false") + ",\"fan_on\":" + String(fanOn ? "true" : "false");
  s += ",\"led_pin\":20,\"fan_pin\":19,\"decision_age_ms\":" + String(decisionValid ? millis() - lastDecision : 0);
  s += wiFiTelemetryFields(); s += dfPlayerFields(); line(s + "}");
}
void readCommands() {
  for (int budget = 0; budget < 256 && Serial0.available(); ++budget) {
    char c = Serial0.read();
    if (c == '\n') { String complete = commandBuffer; commandBuffer = ""; complete.trim(); if (complete.length()) handleCommand(complete); }
    else if (c != '\r') {
      if (commandBuffer.length() < 150) commandBuffer += c;
      else commandBuffer = "";
    }
  }
}
void service() {
  pollDFPlayer(); pollWiFiTransport(handleCommand); readCommands();
  if (automatic && decisionValid && millis() - lastDecision > 15000) {
    decisionValid = false; outputs(false); silence(); people = doorway = rear = -1;
  }
  if (manualActive && millis() - lastManualHeartbeat > 15000) {
    manualActive = false; outputs(false); silence();
    ack(true,"Manual control expired; outputs off");
  }
  if (automatic && decisionValid && alertTrack && millis() - lastAudio >= 20000) {
    playDFPlayer(alertTrack, false); lastAudio = millis(); lastSpokenTrack=alertTrack;
  }
  if (millis() - lastReport >= 1000) { lastReport = millis(); report(); }
}
void handleCommand(const String &command) {
  int n, d, r, value; char extra;
  if (command == "MANUAL_KEEPALIVE") {
    if (!automatic && manualActive) lastManualHeartbeat = millis();
    return;
  }
  if (sscanf(command.c_str(), "COUNT %d %d %d %c", &n, &d, &r, &extra) == 3) {
    if (n < 0 || n > 100 || d < 0 || r < 0 || d + r != n) { ack(false, "Invalid counts"); return; }
    acceptCount(n,d,r); return;
  }
  if (command == "AUTO ON") { automatic = true; manualActive = false; decisionValid = false; lastSpokenTrack=0; outputs(false); silence(); ack(true,"Automatic enabled"); }
  else if (command == "AUTO OFF" || command == "OUTPUTS_OFF") { automatic = false; manualActive = false; decisionValid = false; outputs(false); silence(); ack(true,"Automatic paused; outputs off"); }
  else if (command == "LED ON" || command == "LED OFF") { manualOutput(true, command == "LED ON"); ack(true, ledOn ? "Light on; manual control" : "Light off; manual control"); }
  else if (command == "FAN ON" || command == "FAN OFF") { manualOutput(false, command == "FAN ON"); ack(true, fanOn ? "Fan on; manual control" : "Fan off; manual control"); }
  else if (command == "PREVIEW_ON") { streaming = true; ack(true,"Camera enabled"); }
  else if (command == "PREVIEW_OFF") { streaming = false; ack(true,"Camera paused"); }
  else if (command == "DFPLAYER_STOP") { stopDFPlayer(); lastAudio = millis(); ack(true,"Audio stopped"); }
  else if (command == "DFPLAYER_CHECK") { checkDFPlayer(); ack(true,"Checking player"); }
  else if (sscanf(command.c_str(), "DFPLAYER_VOLUME %d %c", &value, &extra) == 1 && value >= 0 && value <= 30) { bool saved = setDFPlayerVolume(value); ack(saved, saved ? "Volume saved; reading back" : "Volume applied; could not save"); }
  else if (sscanf(command.c_str(), "DFPLAYER_INDEX %d %c", &value, &extra) == 1 && value >= 1 && value <= 3) { playDFPlayer(value, false); lastAudio = millis(); ack(true,"Test audio requested"); }
  else if (command != "STATUS") ack(false,"Unknown command");
  report();
}
void startCamera() {
  Wire.begin(4,5,100000); Wire.setTimeOut(40);
  camera_config_t c = {};
  c.ledc_channel = LEDC_CHANNEL_0; c.ledc_timer = LEDC_TIMER_0;
  c.pin_d0=11; c.pin_d1=9; c.pin_d2=8; c.pin_d3=10; c.pin_d4=12; c.pin_d5=18; c.pin_d6=17; c.pin_d7=16;
  c.pin_xclk=15; c.pin_pclk=13; c.pin_vsync=6; c.pin_href=7;
  c.pin_sccb_sda=-1; c.pin_sccb_scl=-1; c.sccb_i2c_port=0; c.pin_pwdn=-1; c.pin_reset=-1;
  c.xclk_freq_hz=20000000; c.pixel_format=PIXFORMAT_JPEG; c.frame_size=FRAMESIZE_VGA;
  c.jpeg_quality=10; c.fb_count=1; c.fb_location=CAMERA_FB_IN_PSRAM; c.grab_mode=CAMERA_GRAB_WHEN_EMPTY;
  esp_err_t error=esp_camera_init(&c); cameraOk=error==ESP_OK;
  if (cameraOk) {
    sensor_t *sensor=esp_camera_sensor_get();
    // Read the full 4:3 sensor window, then downscale; default QVGA crops the
    // printed elevator scene and can cut off bodies at the lower border.
    if (sensor && sensor->set_res_raw) sensor->set_res_raw(sensor,0,0,0,0,0,0,1600,1200,640,480,true,false);
  }
  if (!cameraOk) line(String("{\"type\":\"camera_error\",\"code\":")+int(error)+"}");
}
void transmitFrame() {
  camera_fb_t *frame=esp_camera_fb_get();
  if (!frame) { ack(false,"No camera frame"); return; }
  if (frame->len > 200000) { esp_camera_fb_return(frame); return; }
  uint32_t id=++frameId;
  line(String("{\"type\":\"frame_begin\",\"id\":")+id+",\"bytes\":"+frame->len+",\"width\":"+frame->width+",\"height\":"+frame->height+"}");
  for (size_t offset=0; offset<frame->len; offset+=384) {
    while (wiFiTransportBacklog()) { service(); delay(1); }
    unsigned char encoded[513]; size_t size=0;
    mbedtls_base64_encode(encoded,sizeof(encoded),&size,frame->buf+offset,min(size_t(384),frame->len-offset)); encoded[size]=0;
    line(String("{\"type\":\"frame_chunk\",\"id\":")+id+",\"data\":\""+reinterpret_cast<char *>(encoded)+"\"}");
    service(); delay(1);
  }
  esp_camera_fb_return(frame);
  line(String("{\"type\":\"frame_end\",\"id\":")+id+"}");
}
void setup() {
  Serial0.begin(115200); commandBuffer.reserve(160);
  gpio_set_level(static_cast<gpio_num_t>(LED_PIN), !LED_ON_LEVEL); pinMode(LED_PIN,OUTPUT);
  gpio_set_level(static_cast<gpio_num_t>(FAN_PIN), HIGH); pinMode(FAN_PIN,OUTPUT); outputs(false);
  beginDFPlayer(); startCamera(); beginWiFiTransport(); report();
}
void loop() {
  service();
  if (streaming && cameraOk && !wiFiTransportBusy() && millis()-lastFrame >= 500) { lastFrame=millis(); transmitFrame(); }
  delay(2);
}
