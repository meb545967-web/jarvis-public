# Jarvis Tracker

An always-on voice assistant for Windows: say "hey jarvis," it transcribes what you say locally, sends it to Claude alongside today's Obsidian note, logs structured facts to your vault, and speaks a reply. Also runs scheduled morning briefs and nightly recaps.

Wake-word detection runs on [openWakeWord](https://github.com/dscripka/openWakeWord) — free, open-source, offline, no account required.

## Setup

See [SETUP.md](./SETUP.md) for the full step-by-step Windows install guide.

Quick version:

1. Install Python 3.11, get an Anthropic API key. (Wake word needs nothing — openWakeWord's models download automatically on first run.)
2. Copy `config.example.json` to `config.json` and fill in your key/paths.
3. `pip install -r requirements.txt`
4. `python jarvis.py` (leave running) and schedule `jarvis_recap.py morning` / `jarvis_recap.py nightly` in Task Scheduler.

`config.json` is gitignored — it holds your real API keys and personal training/business standards and should never be committed. Use `config.example.json` as the template.

## Files

- `jarvis.py` — the always-on wake-word listener.
- `jarvis_recap.py` — scheduled morning/nightly spoken briefs.
- `config.example.json` — template config, safe to share.
- `requirements.txt` — Python dependencies.
