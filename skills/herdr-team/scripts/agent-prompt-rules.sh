#!/usr/bin/env bash
# Usage: bash scripts/agent-prompt-rules.sh [--reader] (<terminal> | --model <id>[:<effort>])
set -eu
skill_dir=$(cd -- "$(dirname -- "$0")/.." && pwd)
exec ruby -rjson -ropen3 - "$skill_dir" "$@" <<'RUBY'
skill_dir = ARGV.shift
reader = ARGV.delete('--reader')

def live_model(terminal)
  output, status = Open3.capture2('hc', 'get', '--json', '--', terminal)
  raise 'cannot read terminal metadata' unless status.success?

  info = JSON.parse(output)
  foreground = info['foreground']
  pid = foreground && foreground['pid']
  unless info['address'].to_s.match?(/\At[[:alnum:]]+\z/) && pid.is_a?(Integer) && pid > 1 && foreground['name'] == 'omp'
    raise 'terminal is not running a local omp process'
  end

  files, status = Open3.capture2('lsof', '-a', '-p', pid.to_s, '-Fn')
  paths = files.scan(%r{^n(.*?/agent/sessions/[^/\n]+/[^/\n]+\.jsonl)$}).flatten.uniq
  raise 'cannot identify one open session log' unless status.success? && paths.size == 1

  # A log may contain older branches. Walk the latest persisted entry's ancestry.
  entries = {}
  leaf = nil
  File.foreach(paths.first) do |line|
    next unless line.end_with?("\n") # A writer may not have finished its last record.
    entry = JSON.parse(line)
    next unless entry['id'] && entry.key?('parentId')
    leaf = entry['id']
    id = level = nil
    case entry['type']
    when 'model_change'
      id = entry['model']
    when 'thinking_level_change'
      level = entry['thinkingLevel']
    when 'message'
      message = entry['message']
      if message && message['role'] == 'assistant'
        provider, model = message.values_at('provider', 'model')
        id = "#{provider}/#{model}" if provider && model
        effort = message.dig('requestControls', 'effort')
        level = effort['tail'] || effort['topLevel'] if effort.is_a?(Hash)
      end
    end
    entries[leaf] = [entry['parentId'], id, level]
  end

  model = effort = nil
  while leaf
    parent, id, level = entries.delete(leaf) || break
    if id
      # An older model's effort does not establish the new model's effort.
      if model && model != id
        raise "cannot resolve effort for #{model}: next older model evidence names #{id}"
      end
      model ||= id
    end
    effort ||= level
    break if model && effort
    leaf = parent
  end
  raise 'cannot resolve both model and effort from the latest session branch' unless model && effort
  [model, effort]
end

begin
  if ARGV.length == 2 && ARGV.first == '--model'
    model, effort = ARGV.last.split(':', 2)
    effort ||= 'not set (planned)'
  elsif ARGV.length == 1 && !ARGV.first.start_with?('-')
    model, effort = live_model(ARGV.first)
  else
    raise 'usage: agent-prompt-rules.sh [--reader] (<terminal> | --model <id>[:<effort>])'
  end

  guides = File.read(File.join(skill_dir, 'references/model-guides.md'))
  guide = guides.split(/(?=^## )/).find { |section| section.lines.first&.chomp == "## `#{model}`" }
  unless guide
    warn "No prompt guide for #{model}. Read the official guides and add its section before assigning work."
    exit 1
  end

  if reader
    guide = guide.split(/(?=^### )/).find { |section| section.start_with?("### When this model is the reader\n") }
    raise "missing reader guidance for #{model}" unless guide
    guide = guide.lines.drop(1).join.strip
  end
  puts "Model: #{model} | Effort: #{effort}"
  puts guide
rescue SystemCallError, JSON::ParserError, KeyError, RuntimeError => e
  warn "Cannot look up prompt rules: #{e.message}"
  exit 2
end
RUBY
