#include <Arduino.h>
#include "navigation.h"

using trial::Key;
using trial::Action;
trial::Reader nav, talk;
trial::Menu menu;
const char *destinations[] = {"Ask", "Mom", "Dad", "Back"};
const char *actions[] = {"", "Highlight", "Selected", "Back to", "Play from"};
bool talking = false;
bool cancelled = false;

void setup() {
  Serial.begin(115200);
  pinMode(1, INPUT_PULLUP);
  pinMode(2, INPUT);
  analogSetPinAttenuation(2, ADC_11db);
}

void loop() {
  const uint32_t now = millis();
  const unsigned mv = analogReadMilliVolts(2);
  const bool held = digitalRead(1) == LOW;
  const auto talkEvent = talk.tick(held ? Key::Select : Key::Released, now);
  const auto key = nav.tick(trial::classify(mv), now);
  if (talkEvent == Key::Select) {
    if (menu.open) {
      menu.open = false;
      menu.cursor = menu.active;
      cancelled = true;
      Serial.printf("Back to %s\n", destinations[menu.active]);
    } else {
      talking = true;
      Serial.printf("Talk held for %s\n", destinations[menu.active]);
    }
  }
  if (!held && talk.armed && (talking || cancelled)) {
    if (talking) Serial.printf("Talk released for %s\n", destinations[menu.active]);
    talking = cancelled = false;
  }
  if (!held && !talking && !cancelled) {
    auto action = menu.press(key);
    if (action != Action::Quiet)
      Serial.printf("%s %s  (%u mV)\n", actions[int(action)],
                    destinations[menu.open ? menu.cursor : menu.active], mv);
  }
  if (Serial.available() && Serial.read() == '?')
    Serial.printf("GPIO2 %u mV, Talk %s, destination %s\n", mv,
                  held ? "held" : "released", destinations[menu.active]);
  delay(3);
}
