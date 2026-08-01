# Jarvis Tracker

An always-on voice assistant for Windows: say a wake word, it transcribes what you say locally, sends it to Claude alongside today's Obsidian note, logs structured facts to your vault, and speaks a reply. Also runs scheduled morning briefs and nightly recaps.

## Setup

See [SETUP.md](./SETUP.md) for the full step-by-step Windows install guide.

Quick version:

1. Install Python 3.11, get a free Picovoice wake-word key, get an Anthropic API key.
2. Copy `config.example.json` to `config.json` and fill in your keys/paths.
3. `pip install -r requirements.txt`
4. `python jarvis.py` (leave running) and schedule `jarvis_recap.py morning` / `jarvis_recap.py nightly` in Task Scheduler.

`config.json` is gitignored — it holds your real API keys and personal training/business standards and should never be committed. Use `config.example.json` as the template.

## Files

- `jarvis.py` — the always-on wake-word listener.
- `jarvis_recap.py` — scheduled morning/nightly spoken briefs.
- `config.example.json` — template config, safe to share.
- `requirements.txt` — Python dependencies.
