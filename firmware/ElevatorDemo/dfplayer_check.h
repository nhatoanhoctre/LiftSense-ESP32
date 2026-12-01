#pragma once
#include <Arduino.h>
void beginDFPlayer();
void checkDFPlayer();
void pollDFPlayer();
void playDFPlayer(int track, bool mp3Folder = true);
void stopDFPlayer();
bool setDFPlayerVolume(int level);
String dfPlayerFields();
