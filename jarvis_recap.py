"""
Jarvis recap - run this on a schedule (Windows Task Scheduler) for the
morning brief and nightly recap. Does not listen for a wake word;
it just runs once, speaks, and exits.

Usage:
    python jarvis_recap.py morning
    python jarvis_recap.py nightly
"""

import sys
import json
import os
import datetime

import pyttsx3
from anthropic import Anthropic

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.json")


def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def note_path_for(vault_path, date):
    return os.path.join(vault_path, f"{date.isoformat()}.md")


def read_note(vault_path, date):
    path = note_path_for(vault_path, date)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return "(no note found for that day)"


def build_prompt(mode, standards, yesterday_note, last_7_notes):
    if mode == "morning":
        return (
            "Give Ronan a short (3-4 sentence) spoken morning brief. "
            "Reference yesterday's numbers vs his standards, and name "
            "one clear focus for today. Be direct, no filler.\n\n"
            f"Standards: {json.dumps(standards)}\n\n"
            f"Yesterday's note:\n{yesterday_note}"
        )
    else:
        return (
            "Give Ronan a short (4-6 sentence) spoken nightly recap of "
            "today, scored against his standards, plus the weekly trend "
            "from the last 7 days of notes. End with one direct question "
            "for him to reflect on. Be direct, no filler.\n\n"
            f"Standards: {json.dumps(standards)}\n\n"
            f"Last 7 days of notes:\n{last_7_notes}"
        )


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "nightly"
    cfg = load_config()

    today = datetime.date.today()
    yesterday = today - datetime.timedelta(days=1)
    yesterday_note = read_note(cfg["vault_path"], yesterday)

    last_7 = []
    for i in range(7):
        d = today - datetime.timedelta(days=i)
        last_7.append(f"--- {d.isoformat()} ---\n{read_note(cfg['vault_path'], d)}")
    last_7_notes = "\n\n".join(last_7)

    client = Anthropic(api_key=cfg["anthropic_api_key"])
    prompt = build_prompt(mode, cfg["standards"], yesterday_note, last_7_notes)

    engine = pyttsx3.init()
    engine.setProperty("rate", cfg.get("tts_rate", 175))

    try:
        resp = client.messages.create(
            model=cfg["claude_model"],
            max_tokens=400,
            messages=[{"role": "user", "content": prompt}],
        )
        text = resp.content[0].text
    except Exception as e:
        # Scheduled task runs unattended - fail loud via speech/print
        # instead of a silent crash with no feedback.
        print(f"[{mode} brief error]: {e}")
        text = f"Jarvis {mode} brief failed to generate. Check the log."

    print(f"[{mode} brief]: {text}")
    engine.say(text)
    engine.runAndWait()


if __name__ == "__main__":
    main()
