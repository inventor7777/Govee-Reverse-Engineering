// Host self-check of the elapsed-time lambdas saved through the ESPHome MCP.
#include <cassert>
#include <cstdint>
#define id(x) x
uint32_t tick;
uint32_t millis() { return tick; }
uint64_t outlet_1_on_ms = 0;
uint32_t outlet_1_started_ms = 0, outlet_1_auto_off_started_ms = 0;
bool outlet_1_timer_active = false, statistics_ready = true;
struct Entity { float state; void publish_state(float x) { state = x; } };
Entity outlet_1_on_time{}, outlet_1{1}, outlet_1_auto_off{1}, outlet_1_auto_off_delay{1};
void record_on_time() {
if (id(outlet_1_timer_active)) {
  const uint32_t now = millis();
  id(outlet_1_on_ms) += uint32_t(now - id(outlet_1_started_ms));
  id(outlet_1_started_ms) = now;
  id(outlet_1_on_time).publish_state(id(outlet_1_on_ms) / 3600000.0);
}
}
bool auto_off_due() {
return id(statistics_ready) && id(outlet_1_auto_off).state && id(outlet_1).state && uint32_t(millis() - id(outlet_1_auto_off_started_ms)) >= uint32_t(id(outlet_1_auto_off_delay).state * 60000.0f);
}
int main() {
  tick = 500; record_on_time(); assert(outlet_1_on_ms == 0);
  outlet_1_timer_active = true;
  outlet_1_started_ms = UINT32_MAX - 99;
  tick = 100; record_on_time(); assert(outlet_1_on_ms == 200);
  tick = 300; record_on_time(); assert(outlet_1_on_ms == 400);
  record_on_time(); assert(outlet_1_on_ms == 400);
  outlet_1_timer_active = false;
  tick = 900; record_on_time(); assert(outlet_1_on_ms == 400);
  outlet_1_auto_off_started_ms = UINT32_MAX - 999;
  tick = 58999; assert(!auto_off_due());
  tick = 59000; assert(auto_off_due());
  outlet_1_auto_off.state = 0; assert(!auto_off_due());
  outlet_1_auto_off.state = 1; outlet_1.state = 0; assert(!auto_off_due());
  outlet_1.state = 1; statistics_ready = false; assert(!auto_off_due());
}

