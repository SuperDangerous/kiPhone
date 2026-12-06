#pragma once
#include "../../include/navigation_adc.h"
namespace trial {
using navigation::Key;
using navigation::classify;
using navigation::Reader;
enum class Action { Quiet, Highlight, Choose, Cancel, Play };
struct Menu {
  enum Destination { Ask, Mom, Dad, Back };
  int active = Ask, cursor = Ask;
  bool open = false;
  Action press(Key key) {
    if (key == Key::Up || key == Key::Down) {
      if (!open) { cursor = active; open = true; }
      cursor = (cursor + (key == Key::Up ? 3 : 1)) % 4;
      return Action::Highlight;
    }
    if (key != Key::Select) return Action::Quiet;
    if (!open) return Action::Play;
    open = false;
    if (cursor == Back) { cursor = active; return Action::Cancel; }
    active = cursor;
    return Action::Choose;
  }
};
}
