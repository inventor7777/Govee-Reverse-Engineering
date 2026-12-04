#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
config_dir=${ESPHOME_CONFIG_DIR:-/Volumes/config/esphome}
ruby tests/govee_network_indicator_test.rb "$config_dir/ESPHomePackages/govee-network-indicator.yaml"
