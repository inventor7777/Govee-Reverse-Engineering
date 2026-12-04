#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
config_dir=${ESPHOME_CONFIG_DIR:-/Volumes/config/esphome}
python3 tests/test-uart-reset.py "$config_dir/ESPHomePackages/uart-addons.yaml"
sh tests/test-govee-network-status.sh
python3 H5106/component/tests/custom_time_test.py "$config_dir/ESPHomePackages/Hardware/govee-h5106.yaml"
echo 'All local Govee YAML checks passed'
