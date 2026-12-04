require "yaml"

package = YAML.safe_load_file(ARGV.fetch(0))
refresh = "govee_refresh_network_indicator"
{
  "wifi" => %w[on_connect on_disconnect],
  "api" => %w[on_client_connected on_client_disconnected]
}.each do |section, events|
  events.each do |event|
    actions = package.fetch(section).fetch(event)
    abort "Missing indicator refresh on #{section}.#{event}" unless actions.include?({"script.execute" => refresh})
  end
end
abort "Missing periodic indicator refresh" unless package.fetch("interval").any? do |entry|
  entry["interval"] == "5s" && entry.fetch("then").include?({"script.execute" => refresh})
end

def indicator_mode(actions, conditions)
  action, value = actions.fetch(0).first
  raise "Expected exactly one indicator action" unless actions.size == 1 && actions.first.size == 1
  if action == "if"
    satisfied = value.fetch("condition").fetch("and").all? do |condition|
      conditions.fetch(condition.to_a.fetch(0))
    end
    indicator_mode(value.fetch(satisfied ? "then" : "else"), conditions)
  elsif action == '${govee_indicator_component}.wifi_icon'
    value.fetch("mode")
  else
    raise "Unexpected indicator action #{action}"
  end
end

script = package.fetch("script").find { |entry| entry["id"] == refresh }.fetch("then")
checks = [
  ["wifi.enabled", nil],
  ["lambda", 'return ${govee_indicator_display};'],
  ["wifi.connected", nil],
  ["api.connected", {"state_subscription_only" => true}]
]
[false, true].repeated_permutation(checks.size) do |enabled, visible, wifi, subscriber|
  states = [enabled, visible, wifi, subscriber]
  expected = if !enabled || !visible
               "off"
             elsif wifi && subscriber
               "connected"
             else
               "connecting"
             end
  actual = indicator_mode(script, checks.zip(states).to_h)
  abort "Indicator returned #{actual} for #{states.inspect}, expected #{expected}" unless actual == expected
end
puts "Server YAML network indicator behavior passed"
