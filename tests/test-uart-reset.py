"""Compile the package lambda against each supported platform API."""
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap

package = Path(sys.argv[1]).read_text()
body = textwrap.dedent(package.split("      - lambda: |-\n", 1)[1].split("\napi:", 1)[0])
body = body.replace("id(${uart_id})", "&device")
stub = """
#include <cassert>
#define ESP_LOGW(...) ((void)0)
#define ESP_LOGI(...) ((void)0)
struct Serial {
  int ends=0, begins=0;
  void end() { ++ends; }
  void begin(int baud, int format) { assert(baud==9600 && format==8); ++begins; }
};
struct Bus {
  Serial serial; bool missing=false; int loads=0;
  Serial *get_hw_serial() { return missing ? nullptr : &serial; }
  int get_baud_rate() { return 9600; }
  int get_config() { return 8; }
  void load_settings(bool dump) { assert(!dump); ++loads; }
};
"""
with tempfile.TemporaryDirectory(prefix="uart-reset-") as directory:
    source, binary = Path(directory) / "test.cpp", Path(directory) / "test"
    for platform in ("USE_LIBRETINY", "USE_ESP32", "USE_ESP8266", "OTHER"):
        checks = "assert(bus.serial.ends==1 && bus.serial.begins==1 && bus.loads==0);"
        if platform in ("USE_ESP32", "USE_ESP8266"):
            checks = "assert(bus.loads==1 && bus.serial.ends==0);"
        elif platform == "OTHER":
            checks = "assert(bus.loads==0 && bus.serial.ends==0);"
        source.write_text(stub + "int main(){ Bus device; Bus &bus=device; auto reset=[&](){\n" + body +
                          "\n};reset();" + checks + "bus.missing=true;reset();}")
        subprocess.run(["clang++", "-std=c++17", f"-D{platform}", str(source), "-o", str(binary)], check=True)
        subprocess.run([str(binary)], check=True)
        print(f"{platform}: UART reset branch passed")
