"""
Jarvis - always-on voice assistant for Windows.
Listens for a custom wake word, transcribes what you say locally,
sends it + today's vault note to Claude, speaks the reply back,
and appends structured logs to your Obsidian vault.

Run this once, leave it running in the background (see SETUP.md
for making it start automatically and stay alive).
"""

import json
import os
import struct
import datetime
import wave
import tempfile

import pyaudio
import pvporcupine
import pyttsx3
from faster_whisper import WhisperModel
from anthropic import Anthropic

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.json")


def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def speak(engine, text):
    print(f"[Jarvis]: {text}")
    engine.say(text)
    engine.runAndWait()


def record_until_silence(stream, frame_length, pa, seconds=6, rate=16000):
    """Records a fixed window after wake word, reusing the already-open
    wake-word stream instead of opening a second input stream on the
    same device (opening two simultaneous streams on one input device
    fails on some Windows audio drivers).
    Fixed window is simple and reliable; a VAD-based cutoff is a nice
    upgrade later but adds complexity."""
    frames = []
    total_frames = int(rate / frame_length * seconds)
    for _ in range(total_frames):
        frames.append(stream.read(frame_length, exception_on_overflow=False))

    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    wf = wave.open(tmp.name, "wb")
    wf.setnchannels(1)
    wf.setsampwidth(pa.get_sample_size(pyaudio.paInt16))
    wf.setframerate(rate)
    wf.writeframes(b"".join(frames))
    wf.close()
    return tmp.name


def transcribe(whisper_model, wav_path):
    segments, _ = whisper_model.transcribe(wav_path)
    return " ".join(seg.text for seg in segments).strip()


def todays_note_path(vault_path):
    today = datetime.date.today().isoformat()
    return os.path.join(vault_path, f"{today}.md")


def read_todays_note(vault_path):
    path = todays_note_path(vault_path)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return ""


def append_to_note(vault_path, text):
    path = todays_note_path(vault_path)
    with open(path, "a", encoding="utf-8") as f:
        f.write("\n" + text + "\n")


def ask_claude(client, model, standards, existing_note, user_said):
    system_prompt = (
        "You are Jarvis, a terse personal tracker assistant for Ronan. "
        "He logs training, business calls/revenue, and farm hours by voice. "
        "When he speaks, do two things:\n"
        "1. Extract any loggable facts (calls made, lifts with weight/reps, "
        "farm hours, revenue, tasks) into a short YAML-ish block.\n"
        "2. Give a brief (1-3 sentence) direct spoken reply - no fluff, "
        "compare against his standards if relevant.\n"
        "Respond in this exact format:\n"
        "LOG:\n<yaml lines or 'none'>\n"
        "SAY:\n<what to speak back>\n\n"
        f"His standards: {json.dumps(standards)}\n\n"
        f"Today's note so far:\n{existing_note}"
    )
    resp = client.messages.create(
        model=model,
        max_tokens=400,
        system=system_prompt,
        messages=[{"role": "user", "content": user_said}],
    )
    return resp.content[0].text


def parse_response(text):
    log_part, say_part = "", ""
    if "LOG:" in text and "SAY:" in text:
        log_part = text.split("LOG:")[1].split("SAY:")[0].strip()
        say_part = text.split("SAY:")[1].strip()
    else:
        say_part = text.strip()
    return log_part, say_part


def fake_claude_response(user_said):
    """Stand-in for ask_claude() used in test_mode, so the full mic ->
    wake word -> transcription -> log -> speak pipeline can be verified
    without an Anthropic API key or any network call."""
    return (
        "LOG:\n"
        f"[TEST MODE] heard: {user_said}\n"
        "SAY:\n"
        f"Test mode. I heard: {user_said}"
    )


def main():
    cfg = load_config()
    test_mode = cfg.get("test_mode", False)

    porcupine = pvporcupine.create(
        access_key=cfg["picovoice_access_key"],
        keyword_paths=[cfg["wake_word_path"]],
    )
    pa = pyaudio.PyAudio()
    audio_stream = pa.open(
        rate=porcupine.sample_rate,
        channels=1,
        format=pyaudio.paInt16,
        input=True,
        frames_per_buffer=porcupine.frame_length,
    )

    whisper_model = WhisperModel(cfg["whisper_model_size"], device="cpu", compute_type="int8")
    tts_engine = pyttsx3.init()
    tts_engine.setProperty("rate", cfg.get("tts_rate", 175))

    if test_mode:
        anthropic_client = None
        print("=== TEST MODE: no Anthropic API key needed, no calls will be made. ===")
        print("=== Set \"test_mode\": false in config.json once you have a real key. ===")
    else:
        anthropic_client = Anthropic(api_key=cfg["anthropic_api_key"])

    print("Jarvis is listening. Say the wake word...")

    try:
        while True:
            pcm = audio_stream.read(porcupine.frame_length, exception_on_overflow=False)
            pcm_unpacked = struct.unpack_from("h" * porcupine.frame_length, pcm)

            keyword_index = porcupine.process(pcm_unpacked)
            if keyword_index >= 0:
                print("Wake word detected. Listening...")
                try:
                    wav_path = record_until_silence(
                        audio_stream, porcupine.frame_length, pa,
                        rate=porcupine.sample_rate,
                    )
                    said = transcribe(whisper_model, wav_path)
                    os.remove(wav_path)
                    print(f"[You said]: {said}")

                    if not said:
                        speak(tts_engine, "Didn't catch that.")
                        continue

                    existing_note = read_todays_note(cfg["vault_path"])
                    if test_mode:
                        raw = fake_claude_response(said)
                    else:
                        raw = ask_claude(
                            anthropic_client, cfg["claude_model"], cfg["standards"],
                            existing_note, said,
                        )
                    log_part, say_part = parse_response(raw)

                    if log_part and log_part.lower() != "none":
                        append_to_note(cfg["vault_path"], log_part)

                    speak(tts_engine, say_part)
                except KeyboardInterrupt:
                    raise
                except Exception as e:
                    # Never let one bad transcription/API call/network
                    # blip kill the always-on listener. Log and keep going.
                    print(f"[Jarvis error, continuing to listen]: {e}")
                    try:
                        speak(tts_engine, "Something went wrong, try again.")
                    except Exception:
                        pass

    except KeyboardInterrupt:
        print("Shutting down.")
    finally:
        audio_stream.close()
        pa.terminate()
        porcupine.delete()


if __name__ == "__main__":
    main()
