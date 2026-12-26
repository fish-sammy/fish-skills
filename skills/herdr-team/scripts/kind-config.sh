#!/bin/zsh
# Build one omp settings file per agent kind, then name installed skills nobody has placed yet.
# Reads references/agent-kinds.yml and the local skill map. Needs Ruby with YAML support.
set -eu
kinds=${0:A:h}/../references/agent-kinds.yml
base=${HERDR_TEAM_DIR:-$HOME/.local/share/herdr-team}
mkdir -p "$base/kinds"
omp skill list --json | jq -r '.skills[].name' | ruby -ryaml -e '
  kinds, map, out = YAML.load_file(ARGV[0]), YAML.load_file(ARGV[1]), ARGV[2]
  files = kinds.to_h do |kind, want|
    pick = ->(type) { want[type].flat_map { |category| map[type].fetch(category) }.uniq }
    [kind, { "skills" => { "manualSkills" => ["!{#{pick["skills"].join(",")}}"] },
             "mcp" => { "allowedServers" => pick["servers"] },
             "disabledExtensions" => map["plugins"].values.flatten - pick["plugins"] }]
  end
  files.each { |kind, settings| File.write("#{out}/#{kind}.yml", settings.to_yaml) }
  placed = (map["skills"].values + map["unassigned"].values).flatten
  installed = STDIN.read.split
  puts "NOT PLACED: #{(installed - placed).join(" ")}" unless (installed - placed).empty?
  puts "NOT INSTALLED: #{(placed - installed).join(" ")}" unless (placed - installed).empty?
' "$kinds" "$base/skill-map.yml" "$base/kinds"
