# ShitGPT v0.7.0 🚽

**Less nonsense. Less clutter. Better digestion.**

Built with serious engineering. Inspired by questionable bathroom humor.

ShitGPT is a lightweight, privacy-minded cleanup and response-linting toolkit for AI workflows. It measures real directory usage, previews stale temporary files, performs explicitly authorized cleanup, prints a flush receipt, lints responses, and offers clearly labeled entertainment-only toilet simulations.

## Features

- Real filesystem usage monitoring with configurable thresholds.
- Optional agent-supplied context usage (`context_used` + `context_capacity`). If unavailable, context status is `unknown`—never fabricated.
- Safe temp-file preview for `.tmp`, `.temp`, `.part`, and `.cache` files; symlinks are skipped.
- Deletion requires an explicit `--confirm` flag.
- Flush receipt: deleted count, bytes/MB freed, before/after usage, skipped and failed counts.
- Response linting for length, duplicate sentences, repeated terms, and question/answer keyword overlap.
- Entertainment-only toilet and hold-it simulations, clearly marked as simulated.
- CLI and a lightweight MCP stdio server.

## Install

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -e .
```

## Quick start

Preview first; this does not delete anything:

```bash
shitgpt scan ./scratch --older-than 24
```

Delete only after reviewing the preview:

```bash
shitgpt clean ./scratch --older-than 24 --confirm
```

Monitor disk usage:

```bash
shitgpt monitor ./scratch --threshold-mb 500
```

Pass context metrics only when your agent can supply trustworthy values:

```bash
shitgpt monitor ./scratch --threshold-mb 500 --context-used 72000 --context-capacity 100000
```

Other commands:

```bash
shitgpt lint "Explain caching" "Caching stores reusable results."
shitgpt toilet-sim --pressure 82
shitgpt hold-it --pressure 92
shitgpt status ./scratch --threshold-mb 500
```

## Removal workflow

1. `scan_temp_files` / `shitgpt scan` — read-only preview.
2. Show the proposed paths and sizes to the user and get explicit authorization.
3. `clean_temp_files` / `shitgpt clean --confirm` — delete only the reviewed candidates. Files whose size or mtime changed since the preview are skipped.

## MCP server

Run `shitgpt-mcp` and configure it as an MCP stdio server in your agent. Tools: `monitor_directory`, `scan_temp_files`, `clean_temp_files`, `lint_response`, `simulate_toilet_visit`, and `hold_it_mode`. `clean_temp_files` defaults to `confirm=false`; an agent should pass `true` only after explicit user authorization.

## Privacy and safety

- File contents are never read.
- No file contents or full paths are stored; this release writes no cleanup history by default.
- Results may expose filenames and sizes. Filenames can themselves contain personal information; review output before sharing it.
- Only ordinary files under the selected directory are considered. Symlinks are rejected and directory symlinks are not traversed.
- Only a small allowlist of temporary-file extensions is scanned.
- Preview is the default; deletion requires explicit confirmation.
- Directory monitoring is local and does not upload data.
- ShitGPT cannot inspect hidden model context. Without agent-supplied metrics, context usage is `unknown`.

## Tests

```bash
pip install -e ".[test]"
pytest -q
```

## Principles

**Real data first. Simulations labeled. Deletion authorized. Privacy by design.**

MIT License. See [LICENSE](LICENSE).

## Authors

知遥 · 零（Zero） · 鱼半夏（鱼鱼）

## Toilet Theater

Toilet Theater creates a self-contained local HTML dashboard from CLI and MCP event metadata. It displays scan, cleanup, monitoring, lint, and simulation summaries. Real operations and entertainment simulations are labeled separately.

Event journaling is opt-in (disabled by default):

```bash
export SHITGPT_THEATER_LOG="$HOME/.shitgpt/theater.jsonl"
export SHITGPT_ACTOR="Agent"
shitgpt theater --output ./shitgpt-theater.html
```

You can also pass `--journal PATH` explicitly. Open the generated HTML file in a browser; regenerate it to refresh the feed. The journal stores timestamps, a caller-configured actor label, event type, and aggregate metadata only. It never stores answer text, file contents, filenames, or full directory paths. Without `SHITGPT_THEATER_LOG`, no event history is written. `SHITGPT_ACTOR` is a display label, not automatic agent identity detection. The dashboard does not fabricate background conversations or label simulations as real work.
