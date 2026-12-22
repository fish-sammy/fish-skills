#!/usr/bin/env bash
# Usage: bash scripts/check-model-guides.sh [config.yml]
set -eu
skill_dir=$(cd -- "$(dirname -- "$0")/.." && pwd)
exec ruby -ryaml - "$skill_dir" "${1:-$HOME/.omp/agent/config.yml}" <<'RUBY'
skill_dir, config_path = ARGV
model_id = %r{[\w.-]+/[\w.@-]+}

begin
  config = YAML.safe_load(File.read(config_path), aliases: true)
  raise ArgumentError, 'expected a configuration mapping' unless config.is_a?(Hash)

  roles, overrides, fallbacks = [
    config['modelRoles'], config.dig('task', 'agentModelOverrides'),
    config.dig('retry', 'fallbackChains')
  ].map do |mapping|
    next {} if mapping.nil?
    raise ArgumentError, 'expected a model settings mapping' unless mapping.is_a?(Hash)
    mapping
  end

  table = File.read(File.join(skill_dir, 'SKILL.md'))[/^## Model per role\n(.*?)(?=^## |\z)/m, 1]
  ids = table && table.lines.grep(/^\|/).join.scan(/`(#{model_id})`/).flatten
  raise ArgumentError, 'no model IDs found in the skill table' if ids.nil? || ids.empty?

  (roles.values + overrides.values + fallbacks.keys + fallbacks.values.flatten).each do |pin|
    next unless pin.is_a?(String)
    match = /\A(#{model_id})(?::[\w-]+)?\z/.match(pin)
    ids << match[1] if match
  end
  ids.reject! { |id| id == 'apple/on-device' || id.start_with?('web/') }

  ids = ids.uniq.sort
  guides_path = File.join(skill_dir, 'references/model-guides.md')
  sources_path = File.join(skill_dir, 'references/model-sources.md')
  guides = File.exist?(guides_path) ? File.read(guides_path) : ''
  sources = File.exist?(sources_path) ? File.read(sources_path) : ''
  documented = guides.scan(/^## `(#{model_id})`[ \t]*$/).flatten
  sourced = sources.scan(%r{^\| `([^`]+)` \| [A-Z][a-z]{2} \d{1,2}, \d{4} \| [^\n]*\]\(https://[^)\n]+\)[^\n]* \|$}).flatten
  missing_guides = ids - documented
  missing_sources = ids - sourced
  missing_guides.each { |id| puts "Missing model guide: #{id}" }
  missing_sources.each { |id| puts "Missing model sources: #{id}" }
  exit 1 unless missing_guides.empty? && missing_sources.empty?
  puts "Model guides and sources: all #{ids.size} IDs covered."
rescue SystemCallError, Psych::Exception, ArgumentError, TypeError => e
  warn "Cannot check model guides: #{e.message}"
  exit 2
end
RUBY
