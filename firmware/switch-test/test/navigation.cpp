#include "../src/navigation.h"
#include <initializer_list>
#include <cassert>
using namespace trial;
int main() {
  struct Band { unsigned low, high; Key key; };
  const Band bands[]={{2522,2731,Key::Released},{1792,1967,Key::Up},{1388,1538,Key::Select},
                      {953,1072,Key::Down},{1132,1264,Key::Ambiguous},{824,932,Key::Ambiguous},
                      {725,825,Key::Ambiguous},{647,740,Key::Ambiguous}};
  for (auto band : bands)
    for (unsigned mv=band.low; mv<=band.high; ++mv) assert(classify(mv)==band.key);
  Reader r;
  uint32_t t = 0xfffffff0;
  auto sample = [&](unsigned mv, unsigned dt) { t += dt; return r.tick(classify(mv), t); };
  assert(sample(1879, 0) == Key::Released && sample(1879, 40) == Key::Released);
  sample(2627, 1); sample(2627, 30);
  sample(1879, 1); sample(2627, 6); sample(1879, 4);
  assert(sample(1879, 29) == Key::Released && sample(1879, 1) == Key::Up);
  assert(sample(1879, 1000) == Key::Released);
  sample(2627, 1); sample(2627, 32); sample(1197, 1);
  assert(sample(1197, 32) == Key::Ambiguous);
  sample(1462, 1); assert(sample(1462, 90) == Key::Released);
  sample(2627, 1); sample(2627, 32); sample(1462, 1);
  assert(sample(1462, 32) == Key::Select);
  for(unsigned mv : {824U, 932U, 1320U, 2250U, 3200U}) assert(classify(mv)==Key::Ambiguous);
  Menu m;
  assert(m.press(Key::Up)==Action::Highlight && m.cursor==Menu::Back);
  assert(m.press(Key::Select)==Action::Cancel && m.active==Menu::Ask);
  m.press(Key::Down); assert(m.cursor==Menu::Mom);
  assert(m.press(Key::Select)==Action::Choose && m.active==Menu::Mom);
  assert(m.press(Key::Select)==Action::Play);
  m.press(Key::Down); assert(m.cursor==Menu::Dad);
  m.press(Key::Down); assert(m.cursor==Menu::Back);
  assert(m.press(Key::Select)==Action::Cancel && m.active==Menu::Mom);
}
