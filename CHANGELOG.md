# Changelog

## 0.7.0

- Added opt-in event journaling for CLI and MCP operations.
- Added a self-contained local HTML Toilet Theater dashboard (`shitgpt theater`).
- Separates real operational events from explicitly simulated entertainment events.
- Stores only timestamps, configurable actor labels, event types, and aggregate metadata; no answer text, file contents, filenames, or full paths.
- Event journaling remains disabled unless `SHITGPT_THEATER_LOG` is configured.
