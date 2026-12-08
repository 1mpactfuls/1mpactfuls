#!/usr/bin/env node
// Copies the CLAUDE_MEM_* values from this repo's .claude/settings.json "env" block into
// ~/.claude-mem/settings.json. claude-mem's worker daemon does not inherit Claude Code's env,
// so the file is the only setting it reliably reads; the container wipes it, so re-apply it each session.
// CLAUDE_MEM_TELEMETRY=0 also records the opt-out in telemetry.json, as `claude-mem telemetry disable` does.
'use strict';
const fs = require('fs');
const path = require('path');
const os = require('os');

try {
  const env = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'settings.json'), 'utf8')).env || {};
  const dir = process.env.CLAUDE_MEM_DATA_DIR || path.join(os.homedir(), '.claude-mem');
  const merge = (file, patch) => {
    const f = path.join(dir, file);
    let cur = {};
    try { cur = JSON.parse(fs.readFileSync(f, 'utf8')); } catch {}
    const next = { ...cur, ...patch };
    if (JSON.stringify(next) === JSON.stringify(cur)) return 0;
    fs.mkdirSync(dir, { recursive: true });
    fs.writeFileSync(f, JSON.stringify(next, null, 2));
    return 1;
  };
  const settings = Object.fromEntries(
    Object.entries(env).filter(([k]) => k.startsWith('CLAUDE_MEM_') && k !== 'CLAUDE_MEM_TELEMETRY'));
  merge('settings.json', settings);
  if (['0', 'false', 'off'].includes(String(env.CLAUDE_MEM_TELEMETRY).toLowerCase())) {
    merge('telemetry.json', { enabled: false });
  }
} catch (e) {
  process.stderr.write(`claude-mem-sync: ${e.message}\n`); // never block session start
}
