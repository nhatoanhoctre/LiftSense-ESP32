#include "dfplayer_check.h"
#include <Preferences.h>

// DFPlayer RX -> ESP GPIO1 (TX), DFPlayer TX -> ESP GPIO2 (RX).
static HardwareSerial player(1);
static uint8_t packet[10], used = 0;
static uint32_t received = 0, valid = 0, bad = 0, nextQuery = 0;
static int state = -1, volume = -1, files = -1, error = -1;
static int phase = -1;
static bool checking = false;
static int pendingTrack = 0, requestedTrack = 0;
static int targetVolume = -1;
static bool volumeSaved = false, restoreVolumePending = false;
static uint32_t bootReadyAt = 0, volumeCommands = 0;
static bool useFolder = true;
static uint32_t playAt = 0, stopAt = 0;

static void query(uint8_t command, uint16_t parameter = 0) {
  if (command == 0x06) ++volumeCommands;
  uint8_t frame[] = {0x7e, 0xff, 0x06, command, 0, 0, 0, 0, 0, 0xef};
  frame[5] = parameter >> 8; frame[6] = parameter & 255;
  uint16_t sum = 0;
  for (int i = 1; i <= 6; ++i) sum += frame[i];
  uint16_t checksum = -sum;
  frame[7] = checksum >> 8; frame[8] = checksum & 255;
  player.write(frame, sizeof(frame));
}

static bool saveVolume(int level) {
  Preferences settings;
  if (!settings.begin("lift-audio", false)) return false;
  bool saved = settings.getInt("volume", -1) == level || settings.putInt("volume", level) == sizeof(int32_t);
  settings.end();
  return saved;
}

void playDFPlayer(int track, bool mp3Folder) {
  if (track < 1 || track > 3) return;
  checkDFPlayer();
  pendingTrack = requestedTrack = track; useFolder = mp3Folder;
  playAt = millis() + 150; stopAt = 0;
  if (int32_t(bootReadyAt - playAt) >= 0) playAt = bootReadyAt + 150;
  nextQuery = millis() + 450;
}

void stopDFPlayer() {
  pendingTrack = requestedTrack = 0; stopAt = 0;
  query(0x16);
  checkDFPlayer(); nextQuery = millis() + 150;
}

bool setDFPlayerVolume(int level) {
  if (level < 0 || level > 30) return false;
  targetVolume = level;
  volumeSaved = saveVolume(level);
  restoreVolumePending = int32_t(millis() - bootReadyAt) < 0;
  if (!restoreVolumePending) query(0x06, level);
  checkDFPlayer(); nextQuery = millis() + 150;
  return volumeSaved;
}

void checkDFPlayer() {
  while (player.available()) player.read();
  received = valid = bad = used = 0;
  state = volume = files = error = -1;
  phase = 0; checking = true; nextQuery = millis();
}

void beginDFPlayer() {
  player.begin(9600, SERIAL_8N1, 2, 1);
  Preferences settings;
  if (settings.begin("lift-audio", true)) {
    int saved = settings.getInt("volume", -1);
    if (saved >= 0 && saved <= 30) { targetVolume = saved; volumeSaved = true; }
    settings.end();
  }
  // Restore once after the module boots. Playback never rewrites the volume.
  // An unconfigured board adopts the module's actual level instead of forcing 10.
  bootReadyAt = millis() + 3500;
  restoreVolumePending = volumeSaved;
  phase = 0; checking = true; nextQuery = bootReadyAt + (restoreVolumePending ? 150 : 0);
}

void pollDFPlayer() {
  int budget = 128;
  while (player.available() && budget-- > 0) {
    uint8_t b = player.read(); ++received;
    if (!used && b != 0x7e) continue;
    packet[used++] = b;
    if (used != sizeof(packet)) continue;
    uint16_t sum = 0;
    for (int i = 1; i <= 6; ++i) sum += packet[i];
    sum += (packet[7] << 8) | packet[8];
    if (packet[1] == 0xff && packet[2] == 6 && packet[9] == 0xef && sum == 0) {
      ++valid;
      int value = (packet[5] << 8) | packet[6];
      switch (packet[3]) {
        case 0x42: state = value; break;
        case 0x43:
          if (value <= 30) {
            volume = value;
            if (targetVolume < 0) { targetVolume = value; volumeSaved = saveVolume(value); }
          }
          break;
        case 0x48: files = value; break;
        case 0x40: error = value; break;
        case 0x3d: requestedTrack = 0; stopAt = 0; state = 0; break;
      }
      used = 0;
    } else {
      ++bad;
      // Resynchronize after noise or a truncated packet.
      int start = 1;
      while (start < 10 && packet[start] != 0x7e) ++start;
      used = 10 - start;
      memmove(packet, packet + start, used);
    }
  }
  if (restoreVolumePending && int32_t(millis() - bootReadyAt) >= 0) {
    query(0x06, targetVolume); restoreVolumePending = false;
    phase = 0; checking = true; nextQuery = millis() + 450;
  }
  if (pendingTrack && !restoreVolumePending && int32_t(millis() - playAt) >= 0) {
    query(useFolder ? 0x12 : 0x03, pendingTrack);
    pendingTrack = 0; stopAt = millis() + 15000;
  }
  if (stopAt && int32_t(millis() - stopAt) >= 0) stopDFPlayer();
  if (checking && int32_t(millis() - nextQuery) >= 0) {
    const uint8_t commands[] = {0x42, 0x43, 0x48, 0x42, 0x43, 0x48};
    if (phase < 6) { query(commands[phase++]); nextQuery = millis() + 800; }
    else checking = false;
  }
}

String dfPlayerFields() {
  return String(",\"dfplayer\":{\"esp_tx\":1,\"esp_rx\":2,\"baud\":9600,\"checking\":") +
    (checking ? "true" : "false") + ",\"rx_bytes\":" + received +
    ",\"valid_packets\":" + valid + ",\"bad_packets\":" + bad +
    ",\"state\":" + state + ",\"volume\":" + volume + ",\"files\":" + files +
    ",\"error\":" + error + ",\"target_volume\":" + targetVolume +
    ",\"volume_saved\":" + (volumeSaved ? "true" : "false") +
    ",\"volume_restore_pending\":" + (restoreVolumePending ? "true" : "false") +
    ",\"volume_set_commands\":" + volumeCommands +
    ",\"requested_track\":" + requestedTrack + "}";
}
