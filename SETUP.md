# Jarvis Tracker — Windows Setup Guide

Exact steps, in order. Do them in this sequence — each one depends on the last.

---

## 1. Install Python

1. Go to python.org/downloads, download Python 3.11 (not 3.12+, some audio libs lag behind).
2. Run the installer. **Check the box "Add Python to PATH"** on the first screen — easy to miss, breaks everything later if skipped.
3. Verify: open Command Prompt (Win+R, type `cmd`), run:
   ```
   python --version
   ```
   Should print `Python 3.11.x`.

## 2. Get a Picovoice account + wake word file

1. Go to console.picovoice.ai, sign up free.
2. Copy your **AccessKey** from the dashboard — you'll paste this into config.json later.
3. Go to the "Porcupine" product tab → "Create Wake Word."
4. Type `Jarvis` (or whatever word you want), select **Windows** as the platform.
5. It trains a model and gives you a `.ppn` file to download. Save it somewhere permanent, e.g. `C:\Jarvis\jarvis_windows.ppn`.

## 3. Get an Anthropic API key

1. Go to console.anthropic.com, sign up if you haven't.
2. Go to "API Keys" → "Create Key." Copy it — you'll only see it once.
3. Add a small amount of credit (a few dollars covers a long time at this usage level).

## 4. Set up the project folder

1. Create `C:\Jarvis` if it doesn't exist, and copy all four files there: `jarvis.py`, `jarvis_recap.py`, `requirements.txt`, `config.json` (already filled in with your vault path and standards).
   **Don't run the project out of a OneDrive-synced folder.** These scripts write to a log file continuously while running, and OneDrive's background sync / "Files On-Demand" placeholders can lock or re-hydrate files mid-write, causing random crashes. `C:\Jarvis` (a plain local folder) avoids that entirely.
2. Open `config.json` in Notepad and fill in:
   - `picovoice_access_key` — from step 2
   - `wake_word_path` — full path to your `.ppn` file
   - `anthropic_api_key` — from step 3 (skip this for now if you just want to test the mic/wake-word pipeline first — see the test mode note below)
   - `vault_path` — already set to your Obsidian daily notes folder, double check it's right

**Test mode:** `config.json` ships with `"test_mode": true`. In this mode `jarvis.py` never calls Anthropic — it just echoes back what it heard so you can confirm your mic, wake word, and transcription work end to end using only the free Picovoice key. Once that's confirmed and you have a real Anthropic key, set `"test_mode": false` to get real logging and replies. (`jarvis_recap.py` — the morning/nightly brief — always needs the real key; test mode only covers the live wake-word assistant.)

## 5. Install the Python packages

1. Open Command Prompt in the `C:\Jarvis` folder (type `cmd` in the folder's address bar in File Explorer, hit Enter).
2. Run:
   ```
   pip install -r requirements.txt
   ```
3. This takes a few minutes — it's downloading Whisper's model dependencies and audio libraries.
4. `pyaudio` ships prebuilt Windows wheels for Python 3.11 now, so `pip install pyaudio` alone should just work. (Older guides suggest `pipwin` — skip it, it's unmaintained and depends on a flaky third-party mirror. If `pip install pyaudio` still fails, fall back to `pip install pipwin` then `pipwin install pyaudio` as a last resort, or use conda.)

## 6. Test the wake-word assistant

1. In the same Command Prompt:
   ```
   python jarvis.py
   ```
2. It should print "Jarvis is listening." Say your wake word out loud.
3. It should print "Wake word detected," then listen for ~6 seconds — say something like "logged four calls today."
4. It should transcribe it, speak a reply, and you should see a new file appear in your vault folder named today's date.
5. If it doesn't detect the wake word: your mic might not be the default input device — check Windows Sound Settings.

## 7. Set it to start automatically and stay running

1. Press Win+R, type `shell:startup`, hit Enter — this opens your Startup folder.
2. Create a shortcut in that folder to a `.bat` file (create this in `C:\Jarvis\start_jarvis.bat`):
   ```
   cd /d C:\Jarvis
   python jarvis.py
   pause
   ```
3. Now it launches automatically every time you log into Windows.

## 8. Schedule the morning brief and nightly recap

1. Open **Task Scheduler** (search it in the Start menu).
2. Click "Create Basic Task."
3. Name it "Jarvis Morning Brief." Trigger: Daily, set your wake-up time.
4. Action: "Start a program."
   - Program/script: `python`
   - Add arguments: `C:\Jarvis\jarvis_recap.py morning`
   - Start in: `C:\Jarvis`
5. Repeat steps 2-4 for "Jarvis Nightly Recap," using `jarvis_recap.py nightly` and your evening time.

---

## What you now have

- Say "Jarvis" anytime your PC is on → it listens, logs what you say into today's vault note, talks back.
- Every morning at your set time → speaks a brief based on yesterday.
- Every night at your set time → speaks a recap scored against your standards, referencing the last 7 days.

## Fixed since first draft

- **Two competing mic streams**: the original code opened a second audio stream to record your answer while the wake-word stream was still open on the same device — could fail with a "device busy" error on some Windows audio drivers. Now it reuses the one open stream.
- **One bad API call used to kill the whole listener**: `jarvis.py` had no error handling around transcription/Claude calls, so a dropped connection or API hiccup would crash the always-on process and it would stop listening until you manually restarted it. Now errors are caught, spoken/logged, and it keeps listening.
- **Pinned `anthropic==0.34.2`** was roughly two years stale (current is 0.116+). Bumped the requirement floor.
- **`pipwin` fallback for pyaudio removed** as the primary path — pyaudio now ships prebuilt Windows wheels, so plain `pip install pyaudio` should work; pipwin is unmaintained and depends on a flaky mirror.

## Known rough edges (fix later, not blockers now)

- **Fixed 6-second recording window** after wake word — if you talk longer, it cuts you off. Can upgrade to silence-detection later if this bugs you.
- **Whisper "base" model** is fast but not perfect on accents/mumbling — bump `whisper_model_size` to `"small"` in config.json for better accuracy at a small speed cost.
- **PC must be on and logged in** for any of this to work — it's not a phone-reachable system.
- **Secrets sit in plaintext `config.json`** — fine for a single-user local machine, but don't sync that file anywhere public (e.g. a public GitHub repo).
