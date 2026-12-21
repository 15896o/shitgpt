# Changelog

## 0.7.0

- Added opt-in event journaling for CLI and MCP operations.
- Added a self-contained local HTML Toilet Theater dashboard (`shitgpt theater`).
- Separates real operational events from explicitly simulated entertainment events.
- Stores only timestamps, configurable actor labels, event types, and aggregate metadata; no answer text, file contents, filenames, or full paths.
- Event journaling remains disabled unless `SHITGPT_THEATER_LOG` is configured.


## 0.8.0
- Added optional explicit Agent self-reported body/mind status via MCP.
- Added per-agent status cards to the self-contained Toilet Theater dashboard.
- Unknown status remains unknown; no mood inference or host-persona injection.
- Simulated body status is clearly labelled separately from self-reported mind status.

- Added optional auto-publishing of the HTML dashboard on each event via SHITGPT_THEATER_HTML.
