"""Exercise the actual native API lambda, including invalid dates and DST."""
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap

package = Path(sys.argv[1]).resolve()
govee_components = package.parents[2] / 'Components/govee'
yaml = package.read_text()
action = yaml.split('    - action: set_custom_time\n', 1)[1]
body = textwrap.dedent(action.split('            time: !lambda |-\n', 1)[1])
source = '''
#include "esphome/components/time/real_time_clock.h"
#include <cassert>
#include <cstdlib>
using namespace esphome;
ESPTime custom_time(int year,int month,int day,int hour,int minute,int second) {
''' + body + '''
}
int main() {
  // ESPHome applies its own timezone; libc mktime() may still use UTC.
  setenv("TZ", "UTC0", 1);tzset();
  auto midnight=custom_time(2026,9,12,0,0,0);
  assert(midnight.year==2026 && midnight.month==9 && midnight.day_of_month==12 &&
         midnight.hour==0 && midnight.minute==0 && midnight.second==0);
  auto t=custom_time(2020,1,1,23,59,0);
  assert(t.timestamp==1577944740 && t.day_of_week==4 && t.day_of_year==1);
  t=custom_time(2020,2,29,12,0,0);assert(t.month==2 && t.day_of_year==60);
  t=custom_time(2026,7,1,12,0,0);
  auto utc=t;utc.recalc_timestamp_utc(false);
  assert(int64_t(utc.timestamp)-t.timestamp==-5*3600);
  for(auto t : {custom_time(2021,2,29,12,0,0),custom_time(2100,2,29,12,0,0),
               custom_time(2026,4,31,12,0,0),custom_time(2026,3,8,2,30,0),
               custom_time(2004,1,1,23,59,0),custom_time(2026,1,1,24,0,0),
               custom_time(2026,1,1,12,60,0),custom_time(2026,1,1,12,0,60),
               custom_time(2026,256,1,12,0,0),custom_time(2106,12,31,12,0,0)})
    assert(t.month==0);
}
'''
with tempfile.TemporaryDirectory(prefix='h5106-custom-clock-') as directory:
    cpp = Path(directory) / 'test.cpp'
    binary = Path(directory) / 'test'
    cpp.write_text(source)
    subprocess.run(['clang++', '-std=c++17', '-fsanitize=address,undefined',
                    '-I', str(govee_components / 'h5106_monitor/tests/stubs'),
                    '-I', str(govee_components / 'tests/stubs'),
                    str(cpp), '-o', str(binary)], check=True)
    subprocess.run([str(binary)], check=True)
print('H5106 custom-time API calendar/epoch/DST checks passed')
